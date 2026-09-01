# scrapecost

Part of the bunsenbrenner.org demo portfolio. A real proof-of-work gate + adaptive, IP-keyed rate
limiter in front of a demo origin — answering the operator's "stop a crawler from reading my
content" ask honestly, not literally.

**What this is NOT**: content-access protection against a human or an LLM agent. Nothing can do
that reliably once a session completes a real browser handshake — see
[`docs/RESEARCH.md`](docs/RESEARCH.md) for the full reasoning, checked against CADS-Tunnel's and
ct-agent's own source.

**What this genuinely IS**: a real cost increase against bulk, scripted scraping. The proof-of-
work challenge (`static/challenge.html`) runs actual SHA-256 search in the browser — not
simulated, not a fixed delay — and its difficulty scales up via a real, keyed sliding-window rate
limiter (`KeyedRateLimiter` in `src/server.py`) the more aggressively one client requests fresh
challenges. One honest visitor pays a near-instant cost; a script scraping the whole site pays a
compounding one.

## Running

```sh
pip install -r requirements.txt
python src/server.py            # serves on :8090 by default
```

Visit `http://127.0.0.1:8090/` — you'll see the proof-of-work page first, then real content once
solved. A `scrapecost_pass` cookie (15 min TTL, HMAC-signed) skips re-solving on subsequent visits
within the window.

## Try the rate-limiting for real

```sh
# One legitimate request: cheap, near-instant difficulty.
curl -s http://127.0.0.1:8090/challenge

# Simulate a scraper hammering the challenge endpoint -- watch the difficulty climb:
for i in $(seq 1 20); do curl -s http://127.0.0.1:8090/challenge; echo; done
```

## Watermarking & TDM opt-out

Alongside the PoW/rate-limit access-cost layer above, this demo also carries a machine-readable
text-and-data-mining opt-out (`/robots.txt`, `Tdm-Reservation`/`X-Robots-Tag` headers,
`/.well-known/tdmrep.json`) and a per-session canary-phrase watermark woven into the gated content,
logged to `ops/watermark-log.ndjson`. See [`docs/WATERMARKING.md`](docs/WATERMARKING.md) for the
full reasoning (including the German/EU legal grounding) and honest caveats.

## Tests

```sh
pip install pytest httpx
pytest tests/
```

## Structure

- `src/server.py` — the FastAPI origin: challenge issuance, solution verification, the
  `KeyedRateLimiter`, signed pass tokens, TDM headers, canary-watermarked content serving.
- `src/tdm.py` — the machine-readable TDM opt-out (robots.txt/tdmrep.json/header/meta generation).
- `src/watermark.py` — the pluggable per-content-type watermark strategy registry + canary log.
- `static/challenge.html` — the real, in-browser proof-of-work solver (vanilla JS, no build step).
- `static/content.html` — the gated content, plain HTML once past the gate.
- `static/theme.css` / `static/i18n.js` — bunsenbrenner.org shared look-and-feel + DE/EN toggle.
- `docs/RESEARCH.md` — the honest-scope research this demo is built around, with codebase
  grounding against CADS-Tunnel and ct-agent's real source.
- `docs/WATERMARKING.md` — the TDM opt-out / watermarking research and architecture.
- `tests/` — real, run tests: a correct solution passes, a wrong one fails, difficulty actually
  scales under repeated challenge requests, TDM headers/files are well-formed, canaries are stable
  per session and logged correctly.

## Manifest / packaging

Not yet packaged for the marketplace — per this project's own convention, that step belongs to
whoever's doing packaging for this demo, once it's handed off, not this repo's own build.
