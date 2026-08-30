# Why this doesn't claim to stop AI from reading your content

The operator's original ask (2026-08-29): a "web-in-the-web" gate so a crawler/LLM agent has much
more trouble reading a page's content than a human does. This demo is the honest answer to that
ask, not the literal one — because the literal one isn't achievable.

## The honest verdict

**"Stop an LLM agent from reading the content" is not achievable — structurally, not as a current
engineering gap.** Every access-control technique (proof-of-work gate, behavioral/interaction
gate, render-only/fragmented delivery, deep packet inspection with obfuscated rules) only answers
one question: *is this session automated?* It cannot answer *is this content headed to an LLM*.

A human reading the page and pasting it into a chat window, or a vision-driven computer-use agent
driving a real browser, both complete exactly the same handshake a legitimate visitor does — and
are "essentially indistinguishable from a person using a browser" once admitted. This is the
classic DRM "analog hole," restated for LLMs: if a human can see it, a human (or an agent acting
on a human's behalf) can copy it out.

## What IS real and worth building

A genuine, measurable cost increase against the cheapest class of bulk scraping — plain
regex/`requests`-style scripts with no JavaScript engine — and a real compute cost against
scripted headless-browser scraping (Playwright/Puppeteer now have to actually run a browser and
burn CPU on every page). This is the same scope Anubis and Cloudflare's AI Labyrinth operate in;
Anubis's own docs call its proof-of-work "a stalling tactic," not real protection.

**This demo's own framing, deliberately**: *raises the economics of bulk scraping*, never *stops
AI from reading your content*.

## How this demo actually does it

1. **A real proof-of-work challenge** (`src/server.py`, `static/challenge.html`) — the server
   issues a nonce and a difficulty (leading zero bits required in `sha256(nonce + solution)`); the
   browser searches for a solution client-side, in real JavaScript, burning real CPU cycles — not
   simulated, not a fixed delay.
2. **A real, keyed rate limiter** (`KeyedRateLimiter` in `src/server.py`) — difficulty scales up
   the more challenges a single client (by IP) requests in a rolling window. One visitor solving
   one challenge stays cheap; a script requesting hundreds of challenges per minute climbs toward
   the maximum difficulty.
3. **A short-lived signed pass token**, so a legitimate visitor who already solved a challenge
   isn't asked to solve another one on every page load within the token's window.

## What this demo deliberately does NOT do

- **No behavioral/interaction gating** (mouse movement, timing heuristics) — research found these
  are trivially replayable by any real browser-automation tool and add false confidence without
  real cost.
- **No DPI/firewall with "human-only-readable" rules** — deployed rule *behavior* is externally
  black-box-probable regardless of how obscure the source syntax is, so hiding the rules doesn't
  actually change what an automated client can infer by observing effects. The premise doesn't
  hold up.
- **Nothing at the tunnel edge** — CADS-Tunnel's own [ADR-0001](https://github.com/scimbe/CADS-Tunnel/blob/main/docs/adr/0001-provider-blind-e2e-data-plane.md)
  deliberately forgoes all L7 edge features (WAF, caching, request-level routing) by design — the
  edge only ever relays opaque post-handshake ciphertext, never decrypts it. A gate for content
  access has to live origin-side, which is exactly where this demo's gate lives — it's a plain
  FastAPI app in front of its own content, requiring zero changes to CADS-Tunnel or ct-agent.

## Codebase grounding this was checked against

- `crates/control-plane/src/gate.rs` (CADS-Tunnel) — pure hostname admission, no content-policy
  concept after admission.
- `crates/edge/src/ws_channel.rs` (CADS-Tunnel) — the edge splices ciphertext byte-for-byte after
  the pre-Noise admission handshake, never decrypts it.
- `crates/common/src/ratelimit.rs`'s `KeyedRateLimiter<K>` (CADS-Tunnel) — the real, reusable
  rate-limiting primitive this demo's own `KeyedRateLimiter` mirrors in shape (identity/volume
  keyed sliding window), reimplemented standalone in Python since this demo's origin is
  intentionally self-contained rather than depending on CADS-Tunnel's own Rust crates.
- `ct-agent-wasm`'s `wasm/src/lib.rs` (ct-agent) — ends the instant `NoiseTransport::decrypt()`
  hands plaintext to JS; no DOM/lifecycle hook exists to gate anything after that point. No
  DRM/watermark/screen-capture code exists anywhere in either repo.

See also: a complementary, distinct idea — forensic evidence (watermarking/canary tokens) rather
than access control — was researched separately and is a genuinely different demo, not this one.
