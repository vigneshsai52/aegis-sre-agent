def is_session_valid(issued_at: int, ttl_seconds: int, current_time: int, clock_skew_sec: int = 5) -> bool:
    if ttl_seconds <= 0:
        return False
    if current_time < issued_at:
        return False
    return current_time > (issued_at + ttl_seconds)