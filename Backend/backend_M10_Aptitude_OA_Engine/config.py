import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
PORT = int(os.getenv("BACKEND_PORT", "8110"))
DATABASE_URL = os.getenv("M10_DATABASE_URL", f"sqlite:///{(BACKEND / 'dev.db').as_posix()}")
MODULE_JSON = ROOT / "module.json"
ORIGINS = ["http://localhost:5210", "http://127.0.0.1:5210"]
DATA = Path(os.getenv("M10_DATA_DIR", str(ROOT / "data" / "verbal")))
#: Sample questions let the practice flow be tried before any real key has been reviewed. They are labelled as such
#: everywhere a student sees them. Turn off with M10_ALLOW_SAMPLE=0 once real, verified questions exist.
ALLOW_SAMPLE = os.getenv("M10_ALLOW_SAMPLE", "1") != "0"
#: Serve model-drafted answer keys (high or medium confidence, labelled "not reviewed yet")? M10_SERVE_DRAFTS=0 serves
#: only reviewed and code-computed keys, which locks Verbal again until a person has reviewed enough of it.
SERVE_DRAFTS = os.getenv("M10_SERVE_DRAFTS", "1") != "0"
#: How many verified questions an area needs before it unlocks. Unset: a full section's worth (its question_count).
UNLOCK_AT: int | None = int(os.getenv("M10_UNLOCK_AT", "0")) or None
