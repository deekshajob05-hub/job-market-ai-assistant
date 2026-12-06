from unittest.mock import patch

from limiter import check_rate_limit


class FakeHeaders:
    def get(self, key):
        return None


class FakeClient:
    host = "127.0.0.1"


class FakeRequest:
    headers = FakeHeaders()
    client = FakeClient()


def test_rate_limit_allows_requests():
    request = FakeRequest()

    with patch("limiter.hourly_requests") as hourly:
        with patch("limiter.daily_requests") as daily:
            hourly.__getitem__.return_value = []
            daily.__getitem__.return_value = []

            allowed, message = check_rate_limit(request)

    assert allowed is True
    assert message is None


def test_rate_limit_blocks_after_limit():
    request = FakeRequest()

    with patch("limiter.hourly_requests") as hourly:
        with patch("limiter.daily_requests") as daily:
            hourly_queue = []
            daily_queue = []

            hourly.__getitem__.return_value = hourly_queue
            daily.__getitem__.return_value = daily_queue

            with patch("limiter.HOURLY_LIMIT", 1):
                first_allowed, _ = check_rate_limit(request)
                second_allowed, message = check_rate_limit(request)

    assert first_allowed is True
    assert second_allowed is False
    assert message == "Hourly rate limit exceeded."