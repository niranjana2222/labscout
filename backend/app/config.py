from pathlib import Path

from pydantic_settings import BaseSettings

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Postgres in docker-compose; SQLite works for local dev and tests.
    database_url: str = "sqlite:///./labscout.db"
    # "hashing" needs no model download; "minilm" uses sentence-transformers.
    embedder: str = "hashing"
    embed_dim: int = 384
    seed_path: Path = ROOT / "data" / "labs.json"
    # OpenAlex asks for a contact email in the "polite pool".
    openalex_mailto: str = "you@berkeley.edu"
    openalex_institution: str = "I95457486"  # UC Berkeley
    recent_papers_per_lab: int = 5
    # Optional: LLM summaries of abstracts. Without a key, summaries are extractive.
    anthropic_api_key: str | None = None
    summary_model: str = "claude-haiku-5-5"
    cors_origins: str = "http://localhost:3000"


settings = Settings()

# Neon (and most hosts) hand out postgresql:// or postgres:// URLs; SQLAlchemy needs
# the psycopg driver named explicitly, so accept the string exactly as copied.
for _prefix in ("postgresql://", "postgres://"):
    if settings.database_url.startswith(_prefix):
        settings.database_url = "postgresql+psycopg://" + settings.database_url[len(_prefix):]
        break
