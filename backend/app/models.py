from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base, Embedding


class Lab(Base):
    __tablename__ = "labs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    pi: Mapped[str] = mapped_column(String(128), index=True)
    title: Mapped[str] = mapped_column(String(128), default="")
    dept: Mapped[str] = mapped_column(String(128), default="")
    group: Mapped[str] = mapped_column(String(256), default="")
    areas: Mapped[list] = mapped_column(JSON, default=list)
    centers: Mapped[list] = mapped_column(JSON, default=list)
    summary: Mapped[str] = mapped_column(Text, default="")
    keywords: Mapped[str] = mapped_column(Text, default="")
    # [{name, url?, note?}] copied from the lab's public roster page; see roster_url.
    students: Mapped[list] = mapped_column(JSON, default=list)
    roster_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    roster_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Joining info from the lab's own page: status is undergrad | closed | grad_only | none | unchecked.
    join_status: Mapped[str] = mapped_column(String(16), default="unchecked", index=True)
    join: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    openalex_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    embedding: Mapped[list | None] = mapped_column(Embedding, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    papers: Mapped[list["Paper"]] = relationship(
        back_populates="lab", cascade="all, delete-orphan", order_by="Paper.year.desc()"
    )

    def search_text(self) -> str:
        key = " ".join(p.title for p in self.papers if p.kind == "key")
        return " ".join(
            [self.pi, self.group, self.summary, self.keywords, " ".join(self.areas), key]
        )


class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16), default="recent")  # "key" | "recent"
    title: Mapped[str] = mapped_column(Text)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    cited_by: Mapped[int] = mapped_column(Integer, default=0)

    lab: Mapped[Lab] = relationship(back_populates="papers")
