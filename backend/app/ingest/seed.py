"""Load the hand-checked lab list (data/labs.json) into the database."""
import json
from pathlib import Path

from sqlalchemy.orm import Session

from ..config import settings
from ..embeddings import get_embedder
from ..models import Lab, Paper


def seed(db: Session, path: Path | None = None) -> int:
    data = json.loads(Path(path or settings.seed_path).read_text())
    emb = get_embedder()
    for row in data["labs"]:
        lab = db.get(Lab, row["id"]) or Lab(id=row["id"])
        for f in ("pi", "title", "dept", "group", "areas", "centers", "summary", "keywords"):
            setattr(lab, f, row.get(f, getattr(lab, f)))
        lab.students = row.get("students", [])
        lab.join = row.get("join")
        lab.join_status = (lab.join or {}).get("status", "unchecked")
        roster = row.get("roster") or {}
        lab.roster_url, lab.roster_note = roster.get("url"), roster.get("note")
        # Replace curated key papers; leave fetched "recent" papers alone.
        lab.papers = [p for p in lab.papers if p.kind != "key"] + [
            Paper(kind="key", title=p["title"], year=p.get("year"), summary=p.get("blurb", ""))
            for p in row.get("papers", [])
        ]
        db.add(lab)
        db.flush()
        lab.embedding = emb.embed(lab.search_text())
    db.commit()
    return len(data["labs"])
