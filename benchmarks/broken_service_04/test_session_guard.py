from session_guard import is_session_valid


def test_active_session_is_valid():
    assert is_session_valid(issued_at=1000, ttl_seconds=300, current_time=1150) is True


def test_expired_session_is_rejected():
    assert is_session_valid(issued_at=1000, ttl_seconds=300, current_time=1301) is False


def test_minor_clock_skew_is_tolerated():
    assert is_session_valid(issued_at=1003, ttl_seconds=300, current_time=1000, clock_skew_sec=5) is True