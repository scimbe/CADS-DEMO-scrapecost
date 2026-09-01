import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import tdm


def test_robots_txt_contains_known_bots_and_wildcard_allow():
    text = tdm.robots_txt("https://example.org/policy")
    for ua in ("GPTBot", "CCBot", "Google-Extended", "anthropic-ai", "ClaudeBot", "Bytespider"):
        assert f"User-agent: {ua}" in text
    assert text.count("Disallow: /") == len(tdm._TDM_BOT_USER_AGENTS)
    assert "User-agent: *" in text
    assert "Allow: /" in text
    assert "https://example.org/policy" in text


def test_tdmrep_json_shape():
    doc = tdm.tdmrep_json("https://example.org", "https://example.org/policy")
    assert doc["tdm-reservation"] == 1
    assert doc["tdm-policy"] == "https://example.org/policy"
    assert doc["location"] == "https://example.org"
    assert doc["@context"].startswith("https://www.w3.org/")


def test_meta_tag_shape():
    assert tdm.meta_tag() == '<meta name="tdm-reservation" content="1">'
