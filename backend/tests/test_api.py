import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app import db as dbmod
from app.ingest.openalex import rebuild_abstract, refresh_lab
from app.ingest.seed import seed
from app.main import app
from app.models import Lab
from app.summarize import extractive


@pytest.fixture()
def client(tmp_path):
    eng = dbmod.make_engine(f"sqlite:///{tmp_path}/t.db")
    dbmod.init_db(eng)
    Session = sessionmaker(bind=eng, expire_on_commit=False)
    with Session() as s:
        seed(s)

    def override():
        with Session() as s:
            yield s

    app.dependency_overrides[dbmod.get_db] = override
    with TestClient(app) as c:
        c.Session = Session
        yield c
    app.dependency_overrides.clear()


def test_meta_and_list(client):
    m = client.get("/meta").json()
    assert m["lab_count"] >= 40 and "AI Safety" in m["areas"] and "Sky" in m["centers"]
    page = client.get("/labs", params={"area": "AI Safety"}).json()
    assert page["total"] >= 5
    assert all("AI Safety" in l["areas"] for l in page["items"])


def test_text_search(client):
    names = [l["pi"] for l in client.get("/labs", params={"q": "vllm"}).json()["items"]]
    assert "Ion Stoica" in names


def test_detail_has_papers_and_email(client):
    d = client.get("/labs/stoica").json()
    assert any("PagedAttention" in p["title"] for p in d["papers"])
    assert "Dear Professor Stoica" in d["email_starter"]
    assert client.get("/labs/nope").status_code == 404


def test_join_info_and_filter(client):
    d = client.get("/labs/levine").json()
    assert d["join_status"] == "undergrad" and d["join"]["steps"]
    assert any("rail.eecs.berkeley.edu" in l["url"] for l in d["join"]["links"])
    page = client.get("/labs", params={"join": "undergrad"}).json()
    assert page["total"] >= 15 and all(l["join_status"] == "undergrad" for l in page["items"])
    assert client.get("/labs", params={"join": "bogus"}).status_code == 422


def test_students_and_roster(client):
    d = client.get("/labs/russell").json()
    assert d["roster_url"].startswith("https://humancompatible.ai")
    assert any(s["name"] == "Micah Carroll" for s in d["students"])
    sky = client.get("/labs/stoica").json()
    assert sky["students"] == [] and "sky.cs.berkeley.edu" in sky["roster_url"]


@pytest.mark.parametrize(
    "interests,expected",
    [
        ("mechanistic interpretability and detecting deception in LLMs", {"steinhardt", "song", "dragan"}),
        ("LLM serving, GPUs and distributed systems", {"stoica", "gonzalez", "keutzer", "zaharia"}),
        ("robot learning and manipulation", {"levine", "abbeel", "goldberg"}),
    ],
)
def test_match_ranks_relevant_labs(client, interests, expected):
    res = client.post("/match", json={"interests": interests, "k": 5}).json()
    top = {r["lab"]["id"] for r in res[:5]}
    assert top & expected, (interests, top)
    assert res[0]["matched_on"]


def test_match_validation(client):
    assert client.post("/match", json={"interests": ""}).status_code == 422


def test_rebuild_abstract_and_extractive():
    inv = {"Hello": [0], "world.": [1], "Second": [2], "sentence.": [3]}
    assert rebuild_abstract(inv) == "Hello world. Second sentence."
    assert extractive("A. " * 200).endswith(".")


def test_openalex_refresh_with_mock(client):
    def handler(req: httpx.Request):
        if req.url.path == "/authors":
            return httpx.Response(200, json={"results": [{"id": "https://openalex.org/A1", "works_count": 9}]})
        return httpx.Response(200, json={"results": [{
            "title": "A New Serving System", "publication_year": 2026, "cited_by_count": 3,
            "abstract_inverted_index": {"We": [0], "serve.": [1]},
            "primary_location": {"landing_page_url": "https://example.org/p"},
        }]})

    mock = httpx.Client(transport=httpx.MockTransport(handler))
    with client.Session() as s:
        lab = s.get(Lab, "stoica")
        assert refresh_lab(s, lab, mock) == 1
        s.commit()
    d = client.get("/labs/stoica").json()
    assert d["papers"][0]["title"] == "A New Serving System"
    assert d["papers"][0]["summary"] == "We serve."
    assert any(p["kind"] == "key" for p in d["papers"])  # curated papers kept
