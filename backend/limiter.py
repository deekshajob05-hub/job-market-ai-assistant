import os
import time
from collections import defaultdict, deque


HOURLY_LIMIT = int(os.getenv("RATE_LIMIT_HOURLY", "20"))
DAILY_LIMIT = int(os.getenv("RATE_LIMIT_DAILY", "300"))


hourly_requests = defaultdict(deque)
daily_requests = defaultdict(deque)


def _get_client_ip(request):
    forwarded = request.headers.get("x-forwarded-for")

    if forwarded:
        return forwarded.split(",")[0].strip()

    if request.client:
        return request.client.host

    return "unknown"


def _cleanup(queue, window_seconds):
    now = time.time()

    while queue and now - queue[0] > window_seconds:
        queue.popleft()


def check_rate_limit(request):
    ip = _get_client_ip(request)
    now = time.time()

    hourly = hourly_requests[ip]
    daily = daily_requests[ip]

    _cleanup(hourly, 60 * 60)
    _cleanup(daily, 24 * 60 * 60)

    if len(hourly) >= HOURLY_LIMIT:
        return False, "Hourly rate limit exceeded."

    if len(daily) >= DAILY_LIMIT:
        return False, "Daily rate limit exceeded."

    hourly.append(now)
    daily.append(now)

    return True, None