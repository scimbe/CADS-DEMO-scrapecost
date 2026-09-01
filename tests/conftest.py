import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

import server as server_module
from watermark import CanaryLog


@pytest.fixture(autouse=True)
def isolate_canary_log(tmp_path, monkeypatch):
    """Every test that touches `/` (even indirectly, via the full solve flow) writes a canary
    emission -- without this, the real ops/watermark-log.ndjson gets polluted with test-run
    entries every time the suite runs. Individual tests may still override this themselves (e.g.
    to inspect a specific tmp_path) -- this just sets a safe default."""
    monkeypatch.setattr(server_module, "canary_log", CanaryLog(str(tmp_path / "test-watermark-log.ndjson")))
