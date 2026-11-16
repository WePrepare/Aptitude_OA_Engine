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
