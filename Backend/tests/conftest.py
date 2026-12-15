import os
import sys
import tempfile
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix="m10-tests-")
os.environ["M10_DATABASE_URL"] = f"sqlite:///{Path(_TMP, 'test.db').as_posix()}"   # before config is imported

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _m04_unreachable(monkeypatch):
    """No test reaches a real M04. Tests of the Skill Graph write replace `_request` themselves."""
    import urllib.error

    from backend_M10_Aptitude_OA_Engine import skill_graph

    def down(method, url, candidate_id, body=None):
        raise urllib.error.URLError("M04 is not running in tests")

    monkeypatch.setattr(skill_graph, "_request", down)
