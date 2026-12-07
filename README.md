# Self-Healing AI SRE & Autonomous PR Control Plane

An autonomous Site Reliability Engineering (SRE) agent that intercepts failing CI/CD builds, isolates implicated modules via Python AST analysis, generates minimal bug fixes across a **zero-cost multi-provider LLM failover router**, verifies patches inside a **network-isolated Docker sandbox**, and opens verified GitHub Pull Requests with root-cause telemetry.

## System Architecture

~~~text
GitHub Actions (CI Failure)
       │
       ▼  POST /api/webhook/ci-failure
┌───────────────────────────────────────────────────────────┐
│ FastAPI Control Plane & Telemetry Store (SQLite)          │
│                                                           │
│  1. AST Context Slicer ──► Extracts implicated files &    │
│                            function signatures from trace │
│                                                           │
│  2. 4-Tier Free LLM Failover Router ($0.00 API Cost)      │
│     ├── Tier 1: Google Gemini (gemini-2.5 / 2.0-flash)    │
│     ├── Tier 2: Groq Cloud (Llama-3.3-70B / GPT-OSS-120B) │
│     └── Tier 3: Local Ollama (qwen2.5-coder:7b fallback)  │
│                                                           │
│  3. Isolated Verification Sandbox                         │
│     └── docker run --network none --memory 512m pytest    │
└──────┬─────────────────────────────────────────────┬──────┘
       │ (If pytest passes)                          │ (If retries exhausted)
       ▼                                             ▼
GitHub REST API (Opens Verified PR)         Escalate to Human + Logs
~~~

## Key Engineering Highlights

* **Zero-Cost High Availability (`$0.00` Spend):** Automatic fallback across Google AI Studio, Groq, and local Ollama prevents single-provider rate limits or outages from stalling incident recovery.
* **Blast-Radius Containment:** Untrusted LLM-generated patches are executed strictly inside ephemeral Docker containers with `--network none`, `--memory 512m`, and `--cpus 1.0`, plus path-traversal guards.
* **Closed-Loop Self-Correction (`Pass@3`):** Feeds exact `pytest` assertion failures back into the LLM up to 3 attempts before escalating to an engineer.
* **AST-Guided Context Slicing:** Parses stack traces and extracts top-level function/class signatures via Python `ast` to keep prompts compact and focused.

## Quickstart

### 1. Build the Offline Test Sandbox
~~~bash
docker build -t sre-python-sandbox -f Dockerfile.sandbox .
~~~

### 2. Configure Free API Keys
~~~bash
cp .env.example backend/.env
# Add your GEMINI_API_KEY and/or GROQ_API_KEY inside backend/.env
~~~

### 3. Install Dependencies & Launch Control Plane
~~~bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
~~~
Open `http://localhost:8000` to view live Pass@1 / Pass@3 telemetry and trigger sandbox runs.

### 4. Run Multi-Repo Benchmark Evaluation
~~~bash
python benchmarks/run_benchmarks.py
~~~