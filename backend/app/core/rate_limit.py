"""In-process rate limit; shortcut: not shared across API replicas."""
from collections import defaultdict, deque
from time import monotonic

from fastapi import Request

WINDOW_SECONDS = 60
MAX_REQUESTS = 10

_hits: dict[str, deque[float]] = defaultdict(deque)


def client_ip(request: Request) -> str:
    # shortcut: ignore X-Forwarded-For until a trusted proxy is configured; clients can spoof it
    if request.client:
        return request.client.host
    return "unknown"


def rate_limit_auth(request: Request) -> bool:
    key = client_ip(request)
    now = monotonic()
    q = _hits[key]
    while q and now - q[0] > WINDOW_SECONDS:
        q.popleft()
    if len(q) >= MAX_REQUESTS:
        return False
    q.append(now)
    return True