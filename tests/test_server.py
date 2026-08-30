"""Real tests against the actual FastAPI app -- no mocking of the PoW/rate-limit logic itself."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient

import server as server_module
from server import app, leading_zero_bits, KeyedRateLimiter


def _solve(nonce: str, difficulty: int) -> str:
    """Brute-force a real solution -- the same search the browser JS does, just in Python for
    the test. Low difficulties only, so this stays fast."""
    attempt = 0
    while True:
        candidate = str(attempt)
        digest = hashlib.sha256((nonce + candidate).encode()).digest()
        if leading_zero_bits(digest) >= difficulty:
            return candidate
        attempt += 1


def test_index_without_pass_serves_challenge_page():
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    assert "proof-of-work" in res.text.lower() or "requesting a challenge" in res.text.lower()


def test_challenge_issues_nonce_and_difficulty():
    client = TestClient(app)
    res = client.get("/challenge")
    assert res.status_code == 200
    body = res.json()
    assert "nonce" in body and "difficulty" in body
    assert body["difficulty"] >= server_module.BASE_DIFFICULTY


def test_correct_solution_is_accepted_and_grants_pass_token():
    client = TestClient(app)
    ch = client.get("/challenge").json()
    solution = _solve(ch["nonce"], ch["difficulty"])
    res = client.post("/solve", json={"nonce": ch["nonce"], "solution": solution})
    assert res.status_code == 200
    assert res.json()["ok"] is True
    assert "scrapecost_pass" in res.cookies


def test_wrong_solution_is_rejected():
    client = TestClient(app)
    ch = client.get("/challenge").json()
    res = client.post("/solve", json={"nonce": ch["nonce"], "solution": "definitely-wrong"})
    assert res.status_code == 400
    assert res.json()["ok"] is False


def test_unknown_nonce_is_rejected():
    client = TestClient(app)
    res = client.post("/solve", json={"nonce": "not-a-real-nonce", "solution": "x"})
    assert res.status_code == 400


def test_valid_pass_token_serves_real_content():
    client = TestClient(app)
    ch = client.get("/challenge").json()
    solution = _solve(ch["nonce"], ch["difficulty"])
    solve_res = client.post("/solve", json={"nonce": ch["nonce"], "solution": solution})
    assert solve_res.status_code == 200

    index_res = client.get("/")
    assert index_res.status_code == 200
    assert "you're through the gate" in index_res.text.lower()


def test_leading_zero_bits_is_correct():
    # 0x00 0xFF -> 8 leading zero bits (first byte all zero, second byte's MSB is set)
    assert leading_zero_bits(bytes([0x00, 0xFF])) == 8
    # 0x0F -> 4 leading zero bits within the byte
    assert leading_zero_bits(bytes([0x0F])) == 4
    # 0xFF -> 0 leading zero bits
    assert leading_zero_bits(bytes([0xFF])) == 0
    # all zero -> full bit count
    assert leading_zero_bits(bytes([0x00, 0x00])) == 16


def test_rate_limiter_difficulty_scales_with_repeated_requests():
    limiter = KeyedRateLimiter(window_secs=60.0)
    now = 1000.0
    first = limiter.difficulty_for("1.2.3.4", now=now)
    # hammer the same key many times within the window
    for i in range(50):
        limiter.difficulty_for("1.2.3.4", now=now + i * 0.01)
    later = limiter.difficulty_for("1.2.3.4", now=now + 1.0)
    assert later > first
    assert later <= server_module.MAX_DIFFICULTY


def test_rate_limiter_is_keyed_independently_per_client():
    limiter = KeyedRateLimiter(window_secs=60.0)
    now = 2000.0
    for i in range(50):
        limiter.difficulty_for("attacker-ip", now=now + i * 0.01)
    honest_difficulty = limiter.difficulty_for("honest-ip", now=now)
    assert honest_difficulty == server_module.BASE_DIFFICULTY


def test_rate_limiter_window_expiry_resets_difficulty():
    limiter = KeyedRateLimiter(window_secs=5.0)
    now = 3000.0
    for i in range(50):
        limiter.difficulty_for("bursty-ip", now=now + i * 0.01)
    escalated = limiter.difficulty_for("bursty-ip", now=now + 0.5)
    assert escalated > server_module.BASE_DIFFICULTY
    # well past the window -- old hits should have aged out, leaving just this one fresh request
    reset = limiter.difficulty_for("bursty-ip", now=now + 100.0)
    assert reset == server_module.BASE_DIFFICULTY
