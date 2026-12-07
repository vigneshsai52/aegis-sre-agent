<div align="center">

# AegisSRE
### Autonomous Self-Healing CI/CD & Verified PR Control Plane

[![Live Control Plane](https://img.shields.io/badge/Live%20Control%20Plane-aegis--sre--agent--frontend.vercel.app-10b981?style=for-the-badge)](https://aegis-sre-agent-frontend.vercel.app)
[![Backend API](https://img.shields.io/badge/Control%20Plane%20API-FastAPI%20%2B%20Uvicorn-6366f1?style=for-the-badge)](https://aegis-sre-agent.onrender.com/api/metrics)
[![API Spend](https://img.shields.io/badge/LLM%20Spend-%240.00-06b6d4?style=for-the-badge)](#core-engineering-pillars)
[![Verification](https://img.shields.io/badge/Sandbox-Isolated%20Docker%20%2B%20pytest-f59e0b?style=for-the-badge)](#core-engineering-pillars)
[![Runtime](https://img.shields.io/badge/Stack-Python%20%C2%B7%20Docker%20%C2%B7%20AST-334155?style=for-the-badge)](#repository-structure)

**An autonomous Site Reliability Engineering (SRE) control plane that intercepts failing CI/CD builds, isolates implicated code via Python AST analysis, synthesizes surgical patches across a zero-cost multi-provider LLM failover chain, verifies every fix inside an offline sandbox, and records full telemetry.**

[Launch Live Control Plane](https://aegis-sre-agent-frontend.vercel.app) • [Inspect Backend Metrics](https://aegis-sre-agent.onrender.com/api/metrics) • [Benchmark Suite](./benchmarks) • [CI Workflow](./.github/workflows/self-heal-ci.yml)

</div>

---

## Executive Summary

Most "AI coding demos" trust raw model output on the first shot, dump entire repositories into expensive prompts, and leave verification to chance. **AegisSRE** is engineered like production SRE infrastructure:

- **Zero-Cost High Availability (`$0.00` Spend):** Routes repair requests across free-tier and local inference providers (Google Gemini, Groq Cloud with `openai/gpt-oss-120b` / `llama-3.3-70b`, and local Ollama) with Pydantic-enforced structured outputs and automatic failover when a provider rate-limits or errors.
- **Surgical AST Context Slicing:** Parses tracebacks and walks Python Abstract Syntax Trees (`ast`) to extract only the implicated modules, functions, and class signatures, keeping prompts sharp, fast, and deterministic.
- **Sandboxed Verification Before Trust:** Evaluates candidate patches with `pytest` inside an isolated environment (`Dockerfile.sandbox` configured with `--network none`, `--memory 512m`, `--cpus 1.0`, and path-traversal guards) so broken code never reaches a Pull Request.
- **Closed-Loop Pass@3 Self-Correction:** Feeds exact `pytest` assertion failures and tracebacks back into the model for up to **3 repair iterations**, tracking attempt counts, routed models, end-to-end latency, and unified diffs in SQLite telemetry.

---

## End-to-End Architecture

```mermaid
flowchart LR
    A["Failing CI / Live Sandbox Trigger"] --> B["Python AST Context Slicer<br/><small>Isolates implicated files & symbols</small>"]
    B --> C["Multi-LLM Failover Router<br/><small>Gemini -> Groq -> Local Ollama</small>"]
    C --> D["Isolated Verification Runner<br/><small>pytest · --network none · 512m cap</small>"]
    D -->|All Tests Pass| E["Verified Patch Diff & PR Flow<br/><small>Persisted to SQLite telemetry</small>"]
    D -->|Assertion Failure, retry up to 3| C
```

---

## Core Engineering Pillars

| Engineering Area | Design Decision | Production & Reliability Impact |
|---|---|---|
| **Fault-Tolerant Multi-LLM Failover** | Cascades across Gemini, Groq Cloud, and Ollama with strict schema validation | Eliminates single-API outages and quota lockups at $0.00 inference cost |
| **AST-Guided Context Slicing** | Extracts only implicated functions/classes from stack traces instead of full files | Lowers token overhead, reduces hallucinated edits, and speeds up patch synthesis |
| **Zero-Trust Verification Sandbox** | Runs `pytest` in a locked-down sandbox (`--network none`, 512m RAM, 1.0 CPU) with path checks | Prevents unsafe execution or directory escape during automated patch testing |
| **Closed-Loop Pass@3 Repair** | Retries up to 3 times using real `pytest` failure feedback on each loop | Turns brittle single-shot generation into verifiable, iterative bug remediation |
| **Observability & Auditability** | Logs every incident run, model route, latency, and unified diff to SQLite | Gives engineers and reviewers full visibility into every automated fix |

---

## Built-In Benchmark Services

AegisSRE ships with realistic broken microservices and unit test suites out of the box, so anyone can trigger end-to-end remediation on demand:

| Service | Module | Failure Mode | Verified Behavior |
|---|---|---|---|
| **01 • E-Commerce Pricing Engine** | `benchmarks/broken_service_01/pricing_engine.py` | `None` coupon handling & discount percentage math | Handles `None` safely, normalizes percentage discounts (`20.0` -> `0.20`), and rounds totals accurately |
| **02 • REST API Paginator** | `benchmarks/broken_service_02/paginator.py` | Off-by-one slice bounds & invalid page input | Slices 1-based pages accurately and raises `ValueError` for invalid page numbers (`page <= 0`) |
| **03 • ISO-8601 Log Parser** | `benchmarks/broken_service_03/log_parser.py` | Naive `:` splitting on timestamps & malformed rows | Preserves ISO-8601 timestamps, parses structured log fields, and handles malformed lines cleanly |
| **04 • Auth Session Guard** | `benchmarks/broken_service_04/session_guard.py` | Inverted expiration logic & clock skew tolerance | Accurately evaluates token expiration and clock-skew grace windows |

---

## Repository Structure

```text
aegis-sre-agent/
├── .github/workflows/self-heal-ci.yml   # CI workflow integration
├── backend/
│   ├── main.py                          # FastAPI control plane & API endpoints
│   ├── agent.py                         # Closed-loop diagnosis, AST slicing & Pass@3 orchestrator
│   ├── router.py                        # Multi-provider free LLM failover router
│   ├── sandbox.py                       # Sandboxed test execution & path guards
│   ├── github_pr.py                     # Automated GitHub Pull Request integration
│   ├── database.py                      # SQLite incident & telemetry store
│   └── dashboard.html                   # Embedded control plane view
├── benchmarks/
│   ├── run_benchmarks.py                # Multi-service benchmark runner
│   └── broken_service_01..04/           # Broken modules + pytest suites
├── frontend/
│   └── index.html                       # Live control plane web UI (Vercel)
├── Dockerfile.sandbox                   # Network-isolated verification container image
└── requirements.txt                     # Backend runtime & test dependencies
```

---

## Quickstart

### 1. Clone & Configure Environment

```bash
git clone https://github.com/vigneshsai52/aegis-sre-agent.git
cd aegis-sre-agent
cp .env.example backend/.env
# Add your GEMINI_API_KEY and/or GROQ_API_KEY inside backend/.env
```

### 2. Run the Control Plane Locally

```bash
pip install -r backend/requirements.txt
uvicorn main:app --app-dir backend --reload --port 8000
```

### 3. Build the Offline Sandbox Image & Run Benchmarks

```bash
docker build -t sre-python-sandbox -f Dockerfile.sandbox .
python benchmarks/run_benchmarks.py
```

---

## Author

**Udayagiri Vignesh Sai** — Backend & Distributed Systems Engineer

- GitHub: [@vigneshsai52](https://github.com/vigneshsai52)
- Live Control Plane: [aegis-sre-agent-frontend.vercel.app](https://aegis-sre-agent-frontend.vercel.app)
