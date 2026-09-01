"""Pluggable content-watermarking layer -- the evidence half of the anti-scraping story this repo
tells (the PoW gate in server.py is the cost/access half). See docs/WATERMARKING.md for the full
reasoning and legal framing this implements.

Architecture: a small strategy registry keyed by content type, mirroring the pattern already used
elsewhere in this portfolio for per-type renderers (manifests/diagram/bundle/src/render/registry.js).
Only a text/HTML strategy is implemented today; the registry exists so an image/audio/PDF strategy
can be added later without touching call sites.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass
from typing import Callable, Protocol

# A fresh secret per process start is fine here -- this is a demo, not a production auth system
# (same rationale as server.py's TOKEN_SECRET). A real deployment would persist this so canary IDs
# survive a restart.
_CANARY_SECRET = secrets.token_bytes(32)

# A small, fixed word list keeps canary phrases readable ("this session is tagged lumen-cobalt-7734")
# instead of looking like an opaque tracking token or injection payload -- deliberately NOT
# zero-width/homoglyph steganography, which research (docs/WATERMARKING.md) found both fragile
# (destroyed by any retype/paraphrase) and actively flagged by AI-security tooling as prompt-
# injection ("ASCII smuggling"). A plain, natural-reading marker survives an LLM's summarization
# far better and doesn't risk the content itself being misclassified.
_WORDS_A = (
    "lumen", "cobalt", "quiet", "amber", "cedar", "ember", "north", "coral",
    "willow", "granite", "violet", "harbor", "meadow", "copper", "linden", "ridge",
)
_WORDS_B = (
    "cobalt", "harbor", "meadow", "granite", "ridge", "ember", "willow", "north",
    "coral", "cedar", "amber", "linden", "quiet", "violet", "lumen", "copper",
)


def _canary_id(session_key: str) -> str:
    """Deterministic per session_key -- repeat views within the same solved session (server.py
    ties session_key to the pass-token's own nonce) must reuse the SAME canary phrase, or the
    'per-session' evidence claim in docs/WATERMARKING.md wouldn't hold. HMAC-derived so it's
    stable without needing any server-side cache."""
    digest = hmac.new(_CANARY_SECRET, session_key.encode(), hashlib.sha256).digest()
    a = _WORDS_A[digest[0] % len(_WORDS_A)]
    b = _WORDS_B[digest[1] % len(_WORDS_B)]
    n = 1000 + (int.from_bytes(digest[2:4], "big") % 9000)
    return f"{a}-{b}-{n}"


@dataclass(frozen=True)
class CanaryEmission:
    canary_id: str
    session_key: str
    client_ip: str
    issued_at: float


class WatermarkStrategy(Protocol):
    """One strategy per content type. `embed` returns the watermarked content; the caller is
    responsible for persisting the returned CanaryEmission via `log_emission`."""

    content_type: str

    def embed(self, content: str, session_key: str, client_ip: str) -> tuple[str, CanaryEmission]:
        ...


class TextCanaryStrategy:
    """Weaves a syntactically-natural, factually-unique 'canary' detail into HTML/text content.
    One canary per session_key (the PoW pass-token nonce) -- repeat views within the same 15-minute
    pass reuse the same canary; a fresh solve gets a fresh one. If this exact phrase later shows up
    verbatim or lightly-paraphrased in an LLM's output, the logged emission ties it back to the
    specific solved session that served it (corroborating evidence, not courtroom-ready proof by
    itself -- see docs/WATERMARKING.md's caveats)."""

    content_type = "text/html"

    def __init__(self, placeholder: str = "{{CANARY_NOTE}}"):
        self.placeholder = placeholder

    def embed(self, content: str, session_key: str, client_ip: str) -> tuple[str, CanaryEmission]:
        canary_id = _canary_id(session_key)
        note = (
            f'<span class="canary-note" data-canary="{canary_id}">Internal reference for this '
            f'reading session: <code>{canary_id}</code>.</span>'
        )
        watermarked = content.replace(self.placeholder, note)
        emission = CanaryEmission(
            canary_id=canary_id,
            session_key=session_key,
            client_ip=client_ip,
            issued_at=time.time(),
        )
        return watermarked, emission


class WatermarkRegistry:
    """Keyed by content type -- `register()` at import time, `get()` at request time. Deliberately
    the same shape as this portfolio's other per-type registries so a future image/audio/PDF
    strategy slots in the same way."""

    def __init__(self) -> None:
        self._strategies: dict[str, WatermarkStrategy] = {}

    def register(self, strategy: WatermarkStrategy) -> None:
        self._strategies[strategy.content_type] = strategy

    def get(self, content_type: str) -> WatermarkStrategy | None:
        return self._strategies.get(content_type)


class CanaryLog:
    """Append-only JSONL log of canary emissions -- one line per (session, canary) pair. Not a
    database; this is a demo, and JSONL matches the `ops/*.ndjson` ledger convention already used
    elsewhere in this portfolio (e.g. CADS-DEMO-sort's deployment-ledger.ndjson)."""

    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)

    def record(self, emission: CanaryEmission) -> None:
        line = json.dumps(
            {
                "canary_id": emission.canary_id,
                "session_key": emission.session_key,
                "client_ip": emission.client_ip,
                "issued_at": emission.issued_at,
            }
        )
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def lookup(self, canary_id: str) -> dict | None:
        """Linear scan -- fine at this log's realistic size (a demo, not production telemetry).
        Used by the (manual, operator-run) forensic-lookup path if a canary ever resurfaces."""
        if not os.path.exists(self.path):
            return None
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec.get("canary_id") == canary_id:
                    return rec
        return None


registry = WatermarkRegistry()
registry.register(TextCanaryStrategy())
