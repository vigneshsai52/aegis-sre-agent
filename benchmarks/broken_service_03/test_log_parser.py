from log_parser import summarize_error_logs


def test_parses_iso_timestamps_with_colons():
    logs = [
        "2026-12-07T10:15:30Z:ERROR:Database connection timeout",
        "2026-12-07T10:15:31Z:INFO:Retrying connection",
        "2026-12-07T10:15:35Z:ERROR:Database connection timeout",
    ]
    assert summarize_error_logs(logs) == {"Database connection timeout": 2}


def test_ignores_blank_and_malformed_lines():
    logs = ["", "   ", "corrupted-line-without-delimiters", "2026-12-07T10:20:00Z:ERROR:Redis OOM"]
    assert summarize_error_logs(logs) == {"Redis OOM": 1}