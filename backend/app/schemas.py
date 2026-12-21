from pydantic import BaseModel, ConfigDict, Field


class PaperOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    kind: str
    title: str
    year: int | None
    url: str | None
    summary: str
    cited_by: int


class LabOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    join_status: str
    pi: str
    title: str
    dept: str
    group: str
    areas: list[str]
    centers: list[str]
    summary: str


class Student(BaseModel):
    name: str
    url: str | None = None
    note: str | None = None


class Link(BaseModel):
    label: str
    url: str


class JoinInfo(BaseModel):
    status: str
    summary: str
    steps: list[str] = []
    links: list[Link] = []
    avoid: list[str] = []
    signals: list[str] = []
    source: str | None = None
    checked: str | None = None


class LabDetail(LabOut):
    join: JoinInfo | None
    papers: list[PaperOut]
    students: list[Student]
    roster_url: str | None
    roster_note: str | None
    email_starter: str


class LabPage(BaseModel):
    total: int
    items: list[LabOut]


class MatchIn(BaseModel):
    interests: str = Field(min_length=2, max_length=4000)
    k: int = Field(10, ge=1, le=50)


class MatchOut(BaseModel):
    lab: LabOut
    score: float
    matched_on: list[str]


class Meta(BaseModel):
    areas: list[str]
    centers: list[str]
    lab_count: int
