import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from watermark import CanaryLog, TextCanaryStrategy, WatermarkRegistry


def test_text_canary_strategy_replaces_placeholder_and_returns_emission():
    strategy = TextCanaryStrategy()
    content, emission = strategy.embed("before {{CANARY_NOTE}} after", "session-1", "1.2.3.4")
    assert "{{CANARY_NOTE}}" not in content
    assert emission.canary_id in content
    assert emission.session_key == "session-1"
    assert emission.client_ip == "1.2.3.4"


def test_two_embeds_produce_different_canary_ids():
    strategy = TextCanaryStrategy()
    _, e1 = strategy.embed("{{CANARY_NOTE}}", "s1", "1.1.1.1")
    _, e2 = strategy.embed("{{CANARY_NOTE}}", "s2", "1.1.1.1")
    assert e1.canary_id != e2.canary_id


def test_registry_get_returns_registered_strategy_by_content_type():
    registry = WatermarkRegistry()
    strategy = TextCanaryStrategy()
    registry.register(strategy)
    assert registry.get("text/html") is strategy
    assert registry.get("image/png") is None


def test_canary_log_records_and_looks_up(tmp_path):
    log = CanaryLog(str(tmp_path / "sub" / "wm.ndjson"))
    strategy = TextCanaryStrategy()
    _, emission = strategy.embed("{{CANARY_NOTE}}", "session-x", "9.9.9.9")
    log.record(emission)

    found = log.lookup(emission.canary_id)
    assert found is not None
    assert found["session_key"] == "session-x"
    assert found["client_ip"] == "9.9.9.9"

    assert log.lookup("no-such-canary-0000") is None


def test_canary_log_lookup_on_missing_file_returns_none(tmp_path):
    log = CanaryLog(str(tmp_path / "never-written.ndjson"))
    assert log.lookup("anything") is None
