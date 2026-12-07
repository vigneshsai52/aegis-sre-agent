import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

DB_PATH = Path(__file__).parent / "sre_telemetry.db"


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incident_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                repo_name TEXT NOT NULL,
                commit_sha TEXT NOT NULL,
                status TEXT NOT NULL,
                attempts INTEGER NOT NULL,
                model_used TEXT NOT NULL,
                failover_triggered INTEGER NOT NULL,
                duration_sec REAL NOT NULL,
                target_file TEXT,
                root_cause TEXT,
                pr_url TEXT,
                diff_preview TEXT
            )
            """
        )
        conn.commit()


def log_incident(record: Dict[str, Any]) -> int:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            INSERT INTO incident_runs (
                created_at, repo_name, commit_sha, status, attempts,
                model_used, failover_triggered, duration_sec,
                target_file, root_cause, pr_url, diff_preview
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                record.get("repo_name", "local/benchmark"),
                record.get("commit_sha", "HEAD"),
                record["status"],
                record["attempts"],
                record.get("model_used", "none"),
                1 if record.get("failover_triggered") else 0,
                round(record.get("duration_sec", 0.0), 2),
                record.get("target_file", ""),
                record.get("root_cause", ""),
                record.get("pr_url", ""),
                record.get("diff_preview", ""),
            ),
        )
        conn.commit()
        return cur.lastrowid


def get_metrics_and_runs(limit: int = 25) -> Dict[str, Any]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM incident_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        runs: List[Dict[str, Any]] = [dict(r) for r in rows]

        total = len(runs)
        healed = [r for r in runs if r["status"] == "healed"]
        pass_at_1 = len([r for r in healed if r["attempts"] == 1])
        failovers = sum(r["failover_triggered"] for r in runs)
        avg_duration = (
            round(sum(r["duration_sec"] for r in healed) / len(healed), 2)
            if healed
            else 0.0
        )

        return {
            "summary": {
                "total_runs": total,
                "healed_count": len(healed),
                "pass_at_1_rate": round((pass_at_1 / total) * 100, 1) if total else 0.0,
                "pass_at_3_rate": round((len(healed) / total) * 100, 1) if total else 0.0,
                "avg_fix_seconds": avg_duration,
                "failover_saves": failovers,
                "estimated_cost_usd": 0.00,
            },
            "runs": runs,
        }