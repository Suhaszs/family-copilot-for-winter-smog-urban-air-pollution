"""Simple in-memory per-IP rate limiter."""
import time
from collections import defaultdict

_HITS = defaultdict(list)


def allow(ip: str, limit: int = 20, window: int = 60) -> bool:
    now = time.time()
    _HITS[ip] = [t for t in _HITS[ip] if now - t < window]
    if len(_HITS[ip]) >= limit:
        return False
    _HITS[ip].append(now)
    return True
