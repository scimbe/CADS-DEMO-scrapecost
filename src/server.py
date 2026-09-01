#!/usr/bin/env python3
"""scrapecost -- a real proof-of-work gate + adaptive rate limiter in front of a demo origin.

Honest scope (see docs/RESEARCH.md for the full reasoning): this does NOT stop an LLM, a human,
or a computer-use browser agent from reading the content -- once past the gate, the page is plain
HTML, exactly as readable by a script as by a person. What it DOES do, for real: make bulk,
scripted, high-volume scraping cost real client-side compute, scaling with how aggressively one
client is hitting the site -- the same honest scope Anubis and Cloudflare's AI Labyrinth operate
in. A single visitor (human or agent) solving one challenge to read one page pays a trivial cost;
a script hammering the site for thousands of pages pays an exponentially growing one.

Flow:
  GET  /             -> valid pass-token cookie?  serve /static/content.html : serve the PoW page
  GET  /challenge     -> issue {nonce, difficulty} -- difficulty is a function of this IP's
                         recent request rate (KeyedRateLimiter below), not a fixed constant
  POST /solve         -> verify sha256(nonce + solution) has `difficulty` leading zero BITS;
                         valid -> short-lived signed pass-token cookie, redirect to content
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from collections import deque

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import tdm
from watermark import CanaryLog, registry as watermark_registry

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "docs")
OPS_DIR = os.path.join(os.path.dirname(__file__), "..", "ops")

# Overridable for tests / non-standard deployments; defaults match this demo's own conventions.
PUBLIC_BASE_URL = os.environ.get("SCRAPECOST_PUBLIC_BASE_URL", "https://scrapecost.bunsenbrenner.org")
TDM_POLICY_URL = f"{PUBLIC_BASE_URL}/docs/WATERMARKING.md"

canary_log = CanaryLog(os.path.join(OPS_DIR, "watermark-log.ndjson"))

# A fresh secret per process start is fine here -- this is a demo, not a production auth system;
# see docs/RESEARCH.md's own honest-scope framing. Real deployment would persist this.
TOKEN_SECRET = secrets.token_bytes(32)
TOKEN_TTL_SECS = 15 * 60
NONCE_TTL_SECS = 2 * 60

# Base PoW difficulty (leading zero BITS the solution hash must have) for a client with no
# recent history. sha256 is 256 bits; difficulty 16 is ~65536 average hash attempts (well under a
# second on any real CPU) -- deliberately cheap for one honest visitor, deliberately painful once
# it compounds under RateLimiter's scaling below.
BASE_DIFFICULTY = 16
MAX_DIFFICULTY = 28  # ~256M average attempts -- multi-second even on fast hardware


class KeyedRateLimiter:
    """Sliding-window request counter, keyed by client identity (IP here). Mirrors the real,
    reusable primitive this demo's research (docs/RESEARCH.md) found in CADS-Tunnel's own
    `crates/common/src/ratelimit.rs` -- same shape (keyed, windowed, counts recent activity),
    reimplemented standalone in Python since this demo's origin doesn't depend on that crate."""

    def __init__(self, window_secs: float = 60.0):
        self.window_secs = window_secs
        self._hits: dict[str, deque[float]] = {}

    def record_and_count(self, key: str, now: float | None = None) -> int:
        now = now if now is not None else time.monotonic()
        q = self._hits.setdefault(key, deque())
        q.append(now)
        cutoff = now - self.window_secs
        while q and q[0] < cutoff:
            q.popleft()
        return len(q)

    def difficulty_for(self, key: str, now: float | None = None) -> int:
        """Difficulty scales with how many challenge requests this key has made in the last
        window -- a single visitor stays near BASE_DIFFICULTY; a script issuing many challenges
        per minute climbs toward MAX_DIFFICULTY. +2 bits per doubling of the hit count."""
        count = self.record_and_count(key, now)
        extra = 0
        n = count
        while n > 1:
            extra += 2
            n //= 2
        return min(BASE_DIFFICULTY + extra, MAX_DIFFICULTY)


class Challenge(BaseModel):
    nonce: str
    difficulty: int
    issued_at: float


class Solution(BaseModel):
    nonce: str
    solution: str


app = FastAPI(title="scrapecost", docs_url=None, redoc_url=None)
app.mount("/docs", StaticFiles(directory=DOCS_DIR), name="docs")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
rate_limiter = KeyedRateLimiter()
_pending_nonces: dict[str, Challenge] = {}  # nonce -> Challenge, for /solve to look up difficulty


@app.middleware("http")
async def tdm_reservation_headers(request: Request, call_next):
    """Machine-readable TDM opt-out on every response -- see src/tdm.py. Redundant with
    robots.txt/tdmrep.json on purpose: Kneschke v. LAION affirmed all of these as valid, and this
    demo leads with the belt-and-suspenders version rather than picking just one."""
    response = await call_next(request)
    response.headers["Tdm-Reservation"] = tdm.TDM_RESERVATION_HEADER
    response.headers["X-Robots-Tag"] = tdm.X_ROBOTS_TAG_VALUE
    return response


def client_key(request: Request) -> str:
    # Real deployments sit behind ct-agent/a real proxy -- X-Forwarded-For would be the real
    # client IP there. Falling back to request.client.host for local/direct testing.
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


def _sign(nonce: str, expires: int) -> str:
    msg = f"{nonce}:{expires}".encode()
    return hmac.new(TOKEN_SECRET, msg, hashlib.sha256).hexdigest()


def make_pass_token() -> str:
    nonce = secrets.token_hex(16)
    expires = int(time.time()) + TOKEN_TTL_SECS
    sig = _sign(nonce, expires)
    return f"{nonce}:{expires}:{sig}"


def verify_pass_token(token: str | None) -> bool:
    if not token:
        return False
    try:
        nonce, expires_s, sig = token.split(":")
        expires = int(expires_s)
    except ValueError:
        return False
    if time.time() > expires:
        return False
    expected = _sign(nonce, expires)
    return hmac.compare_digest(expected, sig)


def leading_zero_bits(digest: bytes) -> int:
    bits = 0
    for byte in digest:
        if byte == 0:
            bits += 8
            continue
        # count leading zero bits within this nonzero byte
        for shift in range(7, -1, -1):
            if byte & (1 << shift):
                return bits
            bits += 1
        return bits
    return bits


@app.get("/robots.txt")
def robots_txt() -> PlainTextResponse:
    return PlainTextResponse(tdm.robots_txt(TDM_POLICY_URL))


@app.get("/.well-known/tdmrep.json")
def tdmrep_json() -> JSONResponse:
    return JSONResponse(tdm.tdmrep_json(PUBLIC_BASE_URL, TDM_POLICY_URL))


@app.get("/")
def index(request: Request) -> Response:
    pass_token = request.cookies.get("scrapecost_pass")
    if not verify_pass_token(pass_token):
        return FileResponse(os.path.join(STATIC_DIR, "challenge.html"))

    with open(os.path.join(STATIC_DIR, "content.html"), encoding="utf-8") as f:
        content = f.read()

    strategy = watermark_registry.get("text/html")
    if strategy is not None:
        # session_key: the pass-token's own nonce, so repeat views within the same solved session
        # (15 min TTL) reuse one canary; a fresh solve gets a fresh one.
        session_key = pass_token.split(":")[0] if pass_token else "unknown"
        content, emission = strategy.embed(content, session_key, client_key(request))
        canary_log.record(emission)
    else:
        content = content.replace("{{CANARY_NOTE}}", "")

    return HTMLResponse(content)


@app.get("/challenge")
def challenge(request: Request) -> JSONResponse:
    key = client_key(request)
    difficulty = rate_limiter.difficulty_for(key)
    nonce = secrets.token_hex(16)
    ch = Challenge(nonce=nonce, difficulty=difficulty, issued_at=time.time())
    _pending_nonces[nonce] = ch
    # prune expired nonces opportunistically -- fine for a demo's traffic volume
    now = time.time()
    for n, c in list(_pending_nonces.items()):
        if now - c.issued_at > NONCE_TTL_SECS:
            _pending_nonces.pop(n, None)
    return JSONResponse({"nonce": nonce, "difficulty": difficulty})


@app.post("/solve")
def solve(body: Solution, response: Response) -> JSONResponse:
    ch = _pending_nonces.get(body.nonce)
    if ch is None:
        return JSONResponse({"ok": False, "error": "unknown or expired nonce"}, status_code=400)
    if time.time() - ch.issued_at > NONCE_TTL_SECS:
        _pending_nonces.pop(body.nonce, None)
        return JSONResponse({"ok": False, "error": "nonce expired"}, status_code=400)

    digest = hashlib.sha256((body.nonce + body.solution).encode()).digest()
    if leading_zero_bits(digest) < ch.difficulty:
        return JSONResponse({"ok": False, "error": "solution does not meet difficulty"}, status_code=400)

    _pending_nonces.pop(body.nonce, None)
    token = make_pass_token()
    out = JSONResponse({"ok": True})
    out.set_cookie("scrapecost_pass", token, max_age=TOKEN_TTL_SECS, httponly=True, samesite="lax")
    return out


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=os.environ.get("SCRAPECOST_HOST", "0.0.0.0"), port=int(os.environ.get("SCRAPECOST_PORT", "8090")))
