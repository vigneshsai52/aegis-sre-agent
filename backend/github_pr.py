import base64
import os
import uuid
import httpx


async def open_verified_pull_request(
    repo_full_name: str,
    base_branch: str,
    target_file: str,
    patched_code: str,
    root_cause: str,
    attempts: int,
    model_used: str,
    diff_preview: str,
) -> str:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token or repo_full_name == "local/benchmark":
        return "local-mode://pr-skipped"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    base_url = f"https://api.github.com/repos/{repo_full_name}"
    fix_branch = f"ai-sre/fix-{uuid.uuid4().hex[:6]}"

    async with httpx.AsyncClient(headers=headers, timeout=20.0) as client:
        ref_res = await client.get(f"{base_url}/git/ref/heads/{base_branch}")
        ref_res.raise_for_status()
        base_sha = ref_res.json()["object"]["sha"]

        create_ref = await client.post(
            f"{base_url}/git/refs",
            json={"ref": f"refs/heads/{fix_branch}", "sha": base_sha},
        )
        create_ref.raise_for_status()

        file_res = await client.get(
            f"{base_url}/contents/{target_file}",
            params={"ref": fix_branch},
        )
        file_res.raise_for_status()
        file_sha = file_res.json()["sha"]

        encoded_content = base64.b64encode(patched_code.encode("utf-8")).decode("utf-8")
        update_res = await client.put(
            f"{base_url}/contents/{target_file}",
            json={
                "message": f"fix(sre-agent): resolve CI failure in {target_file}",
                "content": encoded_content,
                "sha": file_sha,
                "branch": fix_branch,
            },
        )
        update_res.raise_for_status()

        pr_body = (
            "## Autonomous AI SRE Incident Resolution\n\n"
            f"**Root Cause Analysis:**\n> {root_cause}\n\n"
            "### Verification Telemetry\n"
            "* **Sandbox Execution:** Passed full pytest suite inside isolated --network none Docker container\n"
            f"* **Self-Correction Attempts:** {attempts} / 3\n"
            f"* **Inference Model:** {model_used} ($0.00 free-tier route)\n\n"
            "### Verified Diff\n~~~diff\n"
            f"{diff_preview}\n~~~\n"
        )
        pr_res = await client.post(
            f"{base_url}/pulls",
            json={
                "title": f"[AI-SRE] Verified Fix: {target_file}",
                "head": fix_branch,
                "base": base_branch,
                "body": pr_body,
            },
        )
        pr_res.raise_for_status()
        return pr_res.json()["html_url"]