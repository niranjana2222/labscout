"""Pull each PI's most recent papers from OpenAlex (free, no key needed).

Run on a schedule (cron / GitHub Actions) so "recent papers" never go stale.
"""
import logging
from datetime import date

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..embeddings import get_embedder
from ..models import Lab, Paper
from ..summarize import summarize

log = logging.getLogger(__name__)
API = "https://api.openalex.org"


def rebuild_abstract(inv: dict | None) -> str | None:
    """OpenAlex stores abstracts as {word: [positions]}."""
    if not inv:
        return None
    pos = sorted((i, w) for w, idxs in inv.items() for i in idxs)
    return " ".join(w for _, w in pos)


def find_author(client: httpx.Client, name: str) -> str | None:
    r = client.get(
        f"{API}/authors",
        params={
            "search": name,
            "filter": f"last_known_institutions.id:{settings.openalex_institution}",
            "per-page": 5,
            "mailto": settings.openalex_mailto,
        },
    )
    r.raise_for_status()
    results = r.json().get("results", [])
    if not results:
        return None
    best = max(results, key=lambda a: a.get("works_count", 0))
    return best["id"].rsplit("/", 1)[-1]


def recent_works(client: httpx.Client, author_id: str, n: int) -> list[dict]:
    since = date(date.today().year - 2, 1, 1).isoformat()
    r = client.get(
        f"{API}/works",
        params={
            "filter": f"author.id:{author_id},from_publication_date:{since},type:article|preprint",
            "sort": "publication_date:desc",
            "per-page": n,
            "mailto": settings.openalex_mailto,
        },
    )
    r.raise_for_status()
    return r.json().get("results", [])


def refresh_lab(db: Session, lab: Lab, client: httpx.Client, llm: httpx.Client | None = None) -> int:
    if not lab.openalex_id:
        lab.openalex_id = find_author(client, lab.pi)
        if not lab.openalex_id:
            log.warning("No OpenAlex author for %s", lab.pi)
            return 0
    works = recent_works(client, lab.openalex_id, settings.recent_papers_per_lab)
    fresh = []
    for w in works:
        abstract = rebuild_abstract(w.get("abstract_inverted_index"))
        title = w.get("title") or w.get("display_name") or "Untitled"
        fresh.append(
            Paper(
                kind="recent",
                title=title,
                year=w.get("publication_year"),
                url=(w.get("primary_location") or {}).get("landing_page_url") or w.get("id"),
                abstract=abstract,
                summary=summarize(title, abstract, llm),
                cited_by=w.get("cited_by_count", 0),
            )
        )
    lab.papers = [p for p in lab.papers if p.kind == "key"] + fresh
    db.flush()
    # Recent titles sharpen matching toward what the lab does *now*.
    text = lab.search_text() + " " + " ".join(p.title for p in fresh)
    lab.embedding = get_embedder().embed(text)
    return len(fresh)


def refresh_all(db: Session, client: httpx.Client | None = None) -> dict[str, int]:
    client = client or httpx.Client(timeout=30)
    out = {}
    for lab in db.scalars(select(Lab)).all():
        try:
            out[lab.id] = refresh_lab(db, lab, client)
            db.commit()
        except httpx.HTTPError as e:
            db.rollback()
            log.error("OpenAlex failed for %s: %s", lab.pi, e)
            out[lab.id] = -1
    return out
