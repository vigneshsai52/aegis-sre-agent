import os
import subprocess
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from agent import heal_repository
from database import get_metrics_and_runs, init_db, log_incident
from github_pr import open_verified_pull_request

load_dotenv()
init_db()

app = FastAPI(title="AegisSRE — Autonomous Self-Healing CI & PR Control Plane")`napp.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BENCHMARK_CATALOG = {
    "broken_service_01": {
        "title": "01 • E-Commerce Pricing Engine",
        "badge": "TypeError & Discount Math",
        "summary": "Fails when coupon_discount_pct is None and treats percentage inputs (20.0) as raw multipliers.",
    },
    "broken_service_02": {
        "title": "02 • REST API Paginator",
        "badge": "Off-by-One Slice & Input Guard",
        "summary": "Uses 0-based page math for 1-based page numbers and fails to raise ValueError on page <= 0.",
    },
    "broken_service_03": {
        "title": "03 • ISO-8601 Log Parser",
        "badge": "Delimiter Split & Resilience",
        "summary": "Naive split(':') breaks on colons inside ISO timestamps and crashes on malformed log lines.",
    },
    "broken_service_04": {
        "title": "04 • Auth Session Guard",
        "badge": "Inverted Expiry & Clock Skew",
        "summary": "Inverted comparison rejects active tokens while accepting expired ones, ignoring clock skew tolerance.",
    },
}


class GitHubFailureWebhook(BaseModel):
    repo_full_name: str
    base_branch: str = "main"
    commit_sha: str = "HEAD"


@app.get("/api/metrics")
async def api_metrics():
    return get_metrics_and_runs()


@app.get("/api/benchmarks")
async def api_benchmarks():
    bench_root = Path(__file__).resolve().parent.parent / "benchmarks"
    items = []
    for key, meta in BENCHMARK_CATALOG.items():
        folder = bench_root / key
        if not folder.exists():
            continue
        src_file = next((p for p in folder.glob("*.py") if not p.name.startswith("test_")), None)
        test_file = next((p for p in folder.glob("test_*.py")), None)
        items.append({
            "id": key,
            "title": meta["title"],
            "badge": meta["badge"],
            "summary": meta["summary"],
            "source_filename": src_file.name if src_file else "service.py",
            "source_code": src_file.read_text(encoding="utf-8") if src_file else "",
            "test_filename": test_file.name if test_file else "test_service.py",
            "test_code": test_file.read_text(encoding="utf-8") if test_file else "",
        })
    return {"benchmarks": items}


@app.post("/api/demo/heal-benchmark")
async def trigger_local_benchmark_demo(service: str = Query(default="broken_service_01")):
    if service not in BENCHMARK_CATALOG:
        raise HTTPException(status_code=400, detail="Unknown benchmark service")

    bench_dir = Path(__file__).resolve().parent.parent / "benchmarks" / service
    if not bench_dir.exists():
        raise HTTPException(status_code=404, detail="Benchmark folder not found")

    result = heal_repository(str(bench_dir), max_retries=3)
    result["repo_name"] = f"demo/{service}"
    result["commit_sha"] = "interactive-ui"
    result["pr_url"] = "sandbox://verified"
    log_incident(result)
    return result


@app.post("/api/webhook/ci-failure")
async def handle_ci_failure(
    payload: GitHubFailureWebhook,
    x_sre_secret: str = Header(default=""),
):
    expected_secret = os.getenv("SRE_WEBHOOK_SECRET", "")
    if expected_secret and x_sre_secret != expected_secret:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    token = os.getenv("GITHUB_TOKEN", "")
    clone_url = (
        f"https://x-access-token:{token}@github.com/{payload.repo_full_name}.git"
        if token
        else f"https://github.com/{payload.repo_full_name}.git"
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        repo_path = os.path.join(tmp_dir, "target_repo")
        subprocess.run(
            ["git", "clone", "--depth", "1", "--branch", payload.base_branch, clone_url, repo_path],
            check=True,
            capture_output=True,
        )

        result = heal_repository(repo_path, max_retries=3)
        result["repo_name"] = payload.repo_full_name
        result["commit_sha"] = payload.commit_sha

        if result["status"] == "healed":
            pr_url = await open_verified_pull_request(
                repo_full_name=payload.repo_full_name,
                base_branch=payload.base_branch,
                target_file=result["target_file"],
                patched_code=result["patched_code"],
                root_cause=result["root_cause"],
                attempts=result["attempts"],
                model_used=result["model_used"],
                diff_preview=result["diff_preview"],
            )
            result["pr_url"] = pr_url

        log_incident(result)
        return result


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    html_path = Path(__file__).resolve().parent / "dashboard.html"
    return html_path.read_text(encoding="utf-8")