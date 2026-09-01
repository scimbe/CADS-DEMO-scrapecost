"""Machine-readable TDM (text-and-data-mining) opt-out -- the legal-first layer this repo leads
with, per docs/WATERMARKING.md's research: a hidden watermark is *corroborating* evidence, but the
strongest, cheapest, fastest lever for a German/EU operator is a machine-readable reservation under
Art. 4(3) DSM Directive (2019/790) / EU AI Act Art. 53(1)(c) -- robots.txt, X-Robots-Tag, HTML meta
tags, and the W3C TDM Reservation Protocol (TDMRep) are all explicitly affirmed as valid by
Kneschke v. LAION (OLG Hamburg, 10 Dec 2025), which struck down a prose-only Terms-of-Use opt-out
for NOT being machine-readable. This module implements all four, redundantly, on purpose.
"""

from __future__ import annotations

# Known TDM/AI-training crawlers, disallowed explicitly (in addition to the reservation headers
# below) so the intent is legible without relying on any single mechanism. Not exhaustive -- new
# crawler identities appear regularly; this is a demo, review before relying on it in production.
_TDM_BOT_USER_AGENTS = (
    "GPTBot",
    "ChatGPT-User",
    "CCBot",
    "Google-Extended",
    "anthropic-ai",
    "ClaudeBot",
    "Claude-Web",
    "Bytespider",
    "PerplexityBot",
    "Applebot-Extended",
    "Diffbot",
    "cohere-ai",
    "Omgilibot",
    "FacebookBot",
    "ImagesiftBot",
    "Timpibot",
)

TDM_RESERVATION_HEADER = "1"
X_ROBOTS_TAG_VALUE = "noai, noimageai"


def robots_txt(policy_url: str) -> str:
    lines = [
        "# TDM (text-and-data-mining) opt-out under Art. 4(3) DSM Directive (2019/790).",
        "# Machine-readable per Kneschke v. LAION (OLG Hamburg, 10 Dec 2025) -- a prose-only",
        f"# Terms-of-Use reservation was held ineffective for not being machine-readable.",
        f"# See {policy_url} for the human-readable policy this implements.",
        "",
    ]
    for ua in _TDM_BOT_USER_AGENTS:
        lines.append(f"User-agent: {ua}")
        lines.append("Disallow: /")
        lines.append("")
    lines.append("User-agent: *")
    lines.append("Allow: /")
    return "\n".join(lines) + "\n"


def tdmrep_json(base_url: str, policy_url: str) -> dict:
    """W3C TDM Reservation Protocol Community Group draft shape -- see
    https://www.w3.org/community/reports/tdmrep/CG-FINAL-tdmrep-20240202/. Declares a site-wide
    reservation; a real deployment could scope this per-path instead."""
    return {
        "@context": "https://www.w3.org/ns/tdmrep.jsonld",
        "tdm-reservation": 1,
        "tdm-policy": policy_url,
        "location": base_url,
    }


def meta_tag() -> str:
    return '<meta name="tdm-reservation" content="1">'
