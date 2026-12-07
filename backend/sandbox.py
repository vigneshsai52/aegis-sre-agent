import ast
import difflib
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple


def extract_implicated_files(repo_dir: str, traceback_text: str) -> List[str]:
    matches = re.findall(r'([\w./\\-]+\.py):\d+', traceback_text)
    repo_path = Path(repo_dir).resolve()
    candidates: List[str] = []

    for rel in matches:
        normalized = rel.replace("\\", "/")
        if normalized.startswith("test_") or "/test_" in normalized:
            continue
        full_path = (repo_path / normalized).resolve()
        if full_path.exists() and str(full_path).startswith(str(repo_path)):
            rel_clean = full_path.relative_to(repo_path).as_posix()
            if rel_clean not in candidates:
                candidates.append(rel_clean)

    if not candidates:
        for py_file in repo_path.rglob("*.py"):
            if not py_file.name.startswith("test_") and "venv" not in py_file.parts:
                candidates.append(py_file.relative_to(repo_path).as_posix())

    return candidates[:3]


def summarize_ast_symbols(file_path: Path) -> str:
    try:
        source = file_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        symbols = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = [a.arg for a in node.args.args]
                symbols.append(f"def {node.name}({', '.join(args)}) [line {node.lineno}]")
            elif isinstance(node, ast.ClassDef):
                symbols.append(f"class {node.name} [line {node.lineno}]")
        return "\n".join(symbols) if symbols else "No top-level symbols"
    except Exception:
        return "AST parse unavailable"


def compute_unified_diff(old_code: str, new_code: str, filename: str) -> str:
    diff_lines = difflib.unified_diff(
        old_code.splitlines(keepends=True),
        new_code.splitlines(keepends=True),
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
    )
    return "".join(diff_lines)


def run_docker_pytest(repo_dir: str, timeout_sec: int = 60) -> Tuple[bool, str]:
    abs_repo = os.path.abspath(repo_dir)
    docker_cmd = [
        "docker", "run", "--rm",
        "--network", "none",
        "--memory", "512m",
        "--cpus", "1.0",
        "-v", f"{abs_repo}:/workspace",
        "-w", "/workspace",
        "sre-python-sandbox",
        "sh", "-c", "pytest -v --tb=short",
    ]
    try:
        proc = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        combined = f"{proc.stdout}\n{proc.stderr}".strip()
        if proc.returncode == 125 and "daemon" in combined.lower():
            raise FileNotFoundError("Docker daemon unavailable")
        return proc.returncode == 0, combined
    except subprocess.TimeoutExpired:
        return False, "Docker sandbox timed out after 60s."
    except FileNotFoundError:
        # Fallback for cloud hosts (Render / Hugging Face) where Docker-in-Docker is disabled
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-v", "--tb=short"],
            cwd=abs_repo,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        combined = f"{proc.stdout}\n{proc.stderr}".strip()
        return proc.returncode == 0, combined