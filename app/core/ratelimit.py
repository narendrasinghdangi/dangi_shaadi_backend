import time
from collections import defaultdict, deque

from .errors import err

_hits: dict[str, deque] = defaultdict(deque)   # tiny in-memory limiter (per process)


def rate_limit(key: str, limit: int, window: int) -> None:
    q, t = _hits[key], time.monotonic()
    while q and q[0] < t - window:
        q.popleft()
    if len(q) >= limit:
        raise err(429, "Too many attempts. Please try again later.")
    q.append(t)
