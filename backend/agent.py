import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Dict

from router import generate_patch_with_failover
from sandbox import (
    compute_unified_diff,
    extract_implicated_files,
    run_docker_pytest,
    summarize_ast_symbols,
)


def heal_repository(source_repo_dir: str, max_retries: int = 3) -> Dict[str, Any]:
    start_time = time.perf_counter()
    failover_used = False
    last_model = "none"

    with tempfile.TemporaryDirectory() as tmp_dir:
        sandbox_repo = Path(tmp_dir) / "repo"
        shutil.copytree(
            source_repo_dir,
            sandbox_repo,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "venv"),
        )

        passed, error_log = run_docker_pytest(str(sandbox_repo))
        if passed:
            return {
                "status": "already_passing",
                "attempts": 0,
                "model_used": "none",
                "failover_triggered": False,
                "duration_sec": time.perf_counter() - start_time,
            }

        implicated_files = extract_implicated_files(str(sandbox_repo), error_log)
        if not implicated_files:
            return {
                "status": "escalated_no_target",
                "attempts": 0,
                "model_used": "none",
                "failover_triggered": False,
                "duration_sec": time.perf_counter() - start_time,
            }

        originals = {
            rel: (sandbox_repo / rel).read_text(encoding="utf-8")
            for rel in implicated_files
            if (sandbox_repo / rel).exists()
        }

        for attempt in range(1, max_retries + 1):
            context_blocks = []
            for rel in implicated_files:
                fpath = sandbox_repo / rel
                if fpath.exists():
                    ast_map = summarize_ast_symbols(fpath)
                    code_text = fpath.read_text(encoding="utf-8")
                    context_blocks.append(
                        f"FILE: {rel}\nAST SYMBOLS:\n{ast_map}\nCODE:\n---BEGIN CODE---\n{code_text}\n---END CODE---"
                    )

            prompt = (
                "You are a Senior Site Reliability Engineer fixing a failing CI build.\n"
                "Analyze the pytest failure log and implicated source files below.\n"
                "Produce a minimal, clean bug fix that preserves all existing function signatures.\n\n"
                f"IMPLICATED SOURCE FILES:\n{chr(10).join(context_blocks)}\n\n"
                f"DOCKER PYTEST FAILURE LOG:\n{error_log[-3500:]}\n"
            )
            proposal, model_used, did_failover = generate_patch_with_failover(prompt)
            last_model = model_used
            failover_used = failover_used or did_failover

            target_path = (sandbox_repo / proposal.target_file).resolve()
            if not str(target_path).startswith(str(sandbox_repo.resolve())):
                error_log = f"Security violation: invalid target_file {proposal.target_file}"
                continue

            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(proposal.patched_code, encoding="utf-8")

            passed, error_log = run_docker_pytest(str(sandbox_repo))
            if passed:
                old_code = originals.get(proposal.target_file, "")
                diff_text = compute_unified_diff(
                    old_code, proposal.patched_code, proposal.target_file
                )
                return {
                    "status": "healed",
                    "attempts": attempt,
                    "model_used": last_model,
                    "failover_triggered": failover_used,
                    "duration_sec": time.perf_counter() - start_time,
                    "target_file": proposal.target_file,
                    "root_cause": proposal.root_cause,
                    "patched_code": proposal.patched_code,
                    "diff_preview": diff_text,
                }

        return {
            "status": "escalated_to_human",
            "attempts": max_retries,
            "model_used": last_model,
            "failover_triggered": failover_used,
            "duration_sec": time.perf_counter() - start_time,
            "last_error": error_log[-1500:],
        }