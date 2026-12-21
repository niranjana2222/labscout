"""Text embeddings for interest matching.

`hashing` is a dependency-free bag-of-words embedder (unigrams + bigrams with
query-time synonym expansion), good enough for ~100 labs and for tests.
`minilm` uses sentence-transformers/all-MiniLM-L6-v2 (384 dims) for real
semantic matching. Both return L2-normalized vectors so dot = cosine.
"""
import hashlib
import math
import re
from functools import lru_cache

from .config import settings

STOP = set(
    "a an the and or of in on for to with i me my want work working like into "
    "from by at is are be about using use do research".split()
)
SYNONYMS = {
    "interp": "interpretability", "mech": "mechanistic", "rl": "reinforcement learning",
    "llm": "language models", "llms": "language models", "nlp": "natural language processing",
    "cv": "computer vision", "safety": "ai safety alignment", "deception": "alignment safety evaluation",
    "sandbagging": "evaluation safety alignment", "evals": "evaluation", "robots": "robotics robot",
    "infra": "systems distributed", "serving": "llm serving inference", "gpu": "systems efficient inference",
    "crypto": "cryptography", "asr": "speech recognition", "hci": "human computer interaction",
    "db": "databases", "pl": "programming languages",
}


def tokenize(text: str, expand: bool = False) -> list[str]:
    toks = [t for t in re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split() if t not in STOP]
    if expand:
        extra = [w for t in toks if t in SYNONYMS for w in SYNONYMS[t].split()]
        toks += extra
    return toks


class HashingEmbedder:
    def __init__(self, dim: int):
        self.dim = dim

    def _bucket(self, feat: str) -> tuple[int, float]:
        h = int(hashlib.md5(feat.encode()).hexdigest(), 16)
        return h % self.dim, 1.0 if (h >> 64) & 1 else -1.0

    def embed(self, text: str, is_query: bool = False) -> list[float]:
        toks = tokenize(text, expand=is_query)
        feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        v = [0.0] * self.dim
        for f in feats:
            i, sign = self._bucket(f)
            v[i] += sign
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / n for x in v]


class MiniLMEmbedder:
    def __init__(self):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.dim = 384

    def embed(self, text: str, is_query: bool = False) -> list[float]:
        if is_query:
            text = " ".join(tokenize(text, expand=True)) or text
        return self.model.encode(text, normalize_embeddings=True).tolist()


@lru_cache
def get_embedder():
    if settings.embedder == "minilm":
        return MiniLMEmbedder()
    return HashingEmbedder(settings.embed_dim)


def explain(query: str, doc: str, k: int = 4) -> list[str]:
    """Shared terms, for the 'matched on ...' hint shown next to each result."""
    q = tokenize(query, expand=True)
    d = set(tokenize(doc))
    seen, out = set(), []
    for t in q:
        if t in d and t not in seen:
            seen.add(t)
            out.append(t)
    return out[:k]
