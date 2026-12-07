import sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.path.append(str(root / "backend"))
from dotenv import load_dotenv
load_dotenv(root / "backend" / ".env")
from agent import heal_repository
from database import init_db, log_incident
init_db()
for repo in sorted((root / "benchmarks").iterdir()):
    if repo.is_dir():
        print("Testing", repo.name)
        res = heal_repository(str(repo), max_retries=3)
        res["repo_name"] = f"benchmark/{repo.name}"
        res["commit_sha"] = "eval-suite"
        log_incident(res)
        print("  ->", res["status"], "| attempts:", res["attempts"], "| model:", res["model_used"])
