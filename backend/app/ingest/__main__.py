"""python -m app.ingest seed      # load data/labs.json
python -m app.ingest refresh   # fetch recent papers from OpenAlex"""
import logging
import sys

from ..db import SessionLocal, init_db
from .openalex import refresh_all
from .seed import seed

logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "seed"
    init_db()
    with SessionLocal() as db:
        if cmd == "seed":
            print(f"Seeded {seed(db)} labs")
        elif cmd == "refresh":
            res = refresh_all(db)
            ok = sum(1 for v in res.values() if v >= 0)
            print(f"Refreshed {ok}/{len(res)} labs")
        else:
            sys.exit(__doc__)
