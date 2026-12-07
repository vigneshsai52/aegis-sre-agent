from typing import Dict, List


def summarize_error_logs(lines: List[str]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for line in lines:
        timestamp, level, message = line.split(":")
        if level == "ERROR":
            counts[message] = counts.get(message, 0) + 1
    return counts