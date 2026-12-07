import os
from typing import Tuple
from pydantic import BaseModel
from google import genai
from openai import OpenAI


class PatchProposal(BaseModel):
    target_file: str
    root_cause: str
    patched_code: str


def generate_patch_with_failover(prompt: str) -> Tuple[PatchProposal, str, bool]:
    schema_prompt = (
        f"{prompt}\n\n"
        "CRITICAL OUTPUT FORMAT: Return strictly valid JSON matching this schema:\n"
        '{"target_file": "<relative/path/to/file.py>", '
        '"root_cause": "<concise 1-2 sentence explanation of the bug>", '
        '"patched_code": "<complete updated file contents>"}'
    )

    failover_triggered = False
    errors = []

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        client = genai.Client(api_key=gemini_key)
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=schema_prompt,
                    config={"response_mime_type": "application/json"},
                )
                proposal = PatchProposal.model_validate_json(response.text)
                return proposal, model_name, failover_triggered
            except Exception as exc:
                failover_triggered = True
                errors.append(f"{model_name}: {exc}")

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        groq_client = OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=groq_key,
        )
        for groq_model in ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]:
            try:
                response = groq_client.chat.completions.create(
                    model=groq_model,
                    response_format={"type": "json_object"},
                    messages=[{"role": "user", "content": schema_prompt}],
                )
                raw_json = response.choices[0].message.content
                proposal = PatchProposal.model_validate_json(raw_json)
                return proposal, f"groq/{groq_model}", failover_triggered
            except Exception as exc:
                failover_triggered = True
                errors.append(f"{groq_model}: {exc}")

    try:
        ollama_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        ollama_client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama",
        )
        response = ollama_client.chat.completions.create(
            model=ollama_model,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": schema_prompt}],
        )
        raw_json = response.choices[0].message.content
        proposal = PatchProposal.model_validate_json(raw_json)
        return proposal, f"ollama/{ollama_model}", failover_triggered
    except Exception as exc:
        errors.append(f"ollama: {exc}")

    raise RuntimeError(f"All zero-cost LLM providers failed: {' | '.join(errors)}")