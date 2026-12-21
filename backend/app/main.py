from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db, init_db
from .embeddings import explain, get_embedder
from .models import Lab, Paper
from .schemas import LabDetail, LabOut, LabPage, MatchIn, MatchOut, Meta


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="LabScout API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/meta", response_model=Meta)
def meta(db: Session = Depends(get_db)):
    labs = db.scalars(select(Lab)).all()
    return Meta(
        areas=sorted({a for l in labs for a in l.areas}),
        centers=sorted({c for l in labs for c in l.centers}),
        lab_count=len(labs),
    )


@app.get("/labs", response_model=LabPage)
def list_labs(
    q: str | None = None,
    area: str | None = None,
    center: str | None = None,
    join: str | None = Query(None, pattern="^(undergrad|closed|grad_only|none|unchecked)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Lab)
    if q:
        like = f"%{q.lower()}%"
        cols = (Lab.pi, Lab.group, Lab.summary, Lab.keywords, Paper.title)
        stmt = stmt.outerjoin(Lab.papers).where(or_(*[c.ilike(like) for c in cols])).distinct()
    labs = db.scalars(stmt).all()
    # JSON-array filters in Python keep this portable across SQLite and Postgres.
    if join:
        labs = [l for l in labs if l.join_status == join]
    if area:
        labs = [l for l in labs if area in l.areas]
    if center:
        labs = [l for l in labs if center in l.centers]
    labs.sort(key=lambda l: l.pi.split()[-1])
    return LabPage(total=len(labs), items=labs[offset : offset + limit])


def email_starter(lab: Lab) -> str:
    key = next((p for p in lab.papers if p.kind == "key"), None)
    recent = next((p for p in lab.papers if p.kind == "recent"), None)
    paper = recent or key
    hook = (
        f'I read "{paper.title}" ({paper.year}) and I\'m curious about [one specific question it raised].'
        if paper
        else "I've been reading about your group's recent work and I'm curious about [one specific question]."
    )
    last = lab.pi.split()[-1]
    return (
        f"Subject: Undergrad interested in {lab.areas[0] if lab.areas else 'research'} in {lab.group}\n\n"
        f"Dear Professor {last},\n\n"
        f"I'm a [year] EECS student at Berkeley interested in {' and '.join(lab.areas[:2]).lower()}. {hook}\n\n"
        "Relevant background: [1-2 lines: a project, course, or skill that fits this lab].\n\n"
        "Would you or someone in your group be open to a short chat about undergraduate research "
        "next semester? I can commit about [hours] hours a week. My resume is attached.\n\n"
        "Thank you,\n[Your name]\n\n"
        "(Rewrite this in your own words. Some professors ask for no AI-written emails, "
        "and if the lab posts a form, use that first.)"
    )


@app.get("/labs/{lab_id}", response_model=LabDetail)
def get_lab(lab_id: str, db: Session = Depends(get_db)):
    lab = db.get(Lab, lab_id)
    if not lab:
        raise HTTPException(404, "Lab not found")
    recent = [p for p in lab.papers if p.kind == "recent"]
    key = [p for p in lab.papers if p.kind == "key"]
    return LabDetail(
        **LabOut.model_validate(lab).model_dump(),
        papers=recent + key,
        students=lab.students or [],
        join=lab.join,
        roster_url=lab.roster_url,
        roster_note=lab.roster_note,
        email_starter=email_starter(lab),
    )


@app.post("/match", response_model=list[MatchOut])
def match(body: MatchIn, db: Session = Depends(get_db)):
    qv = get_embedder().embed(body.interests, is_query=True)
    if db.bind.dialect.name == "postgresql":
        # pgvector cosine distance, served by the HNSW index (see migrations note in README).
        rows = db.execute(
            text("SELECT id, 1 - (embedding <=> CAST(:q AS vector)) AS s FROM labs "
                 "WHERE embedding IS NOT NULL ORDER BY embedding <=> CAST(:q AS vector) LIMIT :k"),
            {"q": str(qv), "k": body.k},
        ).all()
        scored = [(db.get(Lab, r.id), float(r.s)) for r in rows]
    else:
        labs = db.scalars(select(Lab).where(Lab.embedding.is_not(None))).all()
        scored = sorted(
            ((l, sum(a * b for a, b in zip(qv, l.embedding))) for l in labs),
            key=lambda t: t[1],
            reverse=True,
        )[: body.k]
    return [
        MatchOut(lab=l, score=round(s, 4), matched_on=explain(body.interests, l.search_text()))
        for l, s in scored
        if s > 0
    ]
