# LedgerGuard AI — Hybrid ERP & Applied AI Invoice Auditing Engine

**LedgerGuard AI** is a production-grade Accounts Payable (AP) auditing system that automates **Two-Way / Three-Way Matching** between unstructured PDF Invoices and ERP Purchase Orders—preventing overbilling, phantom line items, tax discrepancies, and duplicate invoice payouts.

Unlike generic "chat-with-PDF" wrappers, LedgerGuard AI separates **probabilistic semantic extraction (LLMs)** from **deterministic financial math (`Decimal`)** and **transactional state machines**, connected asynchronously via **HMAC-SHA256 signed, idempotent webhooks**.

---

## Architecture Overview

```text
[Frontend: Vue 3 + Pinia + Tailwind]
                 │
                 ▼ (REST API)
+-------------------------------------------------------+
|        CORE ERP & ORCHESTRATOR (Laravel 11 / PHP 8.3) |
|  • Vendors, Purchase Orders, Invoices, State Machine  |
|  • Async Queue Jobs (DispatchInvoiceAuditJob + Retry) |
|  • Idempotent Webhook Receiver (HMAC-SHA256 + Locks)  |
|  • Protected Internal Tool API (POs, Duplicates, SKU) |
|  • FinOps Observability (Tokens, Cost USD, Latency)   |
+-------------------------------------------------------+
       │ (1. Signed Async Job)          ▲ (2. ERP Tool Calling)
       ▼                                │ (3. Signed Result Webhook)
+-------------------------------------------------------+
|          AI AUDIT ENGINE (Python 3.12 / FastAPI)      |
|  • PDF Text Extraction (PyMuPDF)                      |
|  • Structured Outputs (Pydantic v2 + Literal Quotes)  |
|  • Multi-Model Resilience (OpenAI -> Anthropic)       |
|  • Deterministic Decimal Math & HITL Risk Governance  |
|  • Automated Evals Suite (Golden Dataset + Recall CI) |
+-------------------------------------------------------+
```

### Key Engineering Highlights
- **Zero LLM Arithmetic Hallucinations:** LLMs extract unstructured fields and align descriptions, while Python `Decimal` enforces exact line totals, tax rates, quantity caps, and >10% critical variance thresholds.
- **Cryptographic & Idempotent Boundaries:** Bidirectional `HMAC-SHA256` payload verification (`hash_equals` / `hmac.compare_digest`) + `X-Idempotency-Key` with row-level `SELECT ... FOR UPDATE` locking prevents replay attacks and duplicate audit records on network retries.
- **Anti-Hallucination Evidence Grounding:** Every flagged discrepancy requires a verbatim `evidence_quote` extracted from the invoice document.
- **Risk-Aware Human-in-the-Loop (HITL):**
  - `auto_approve`: Zero discrepancies + `confidence_score >= 0.95` + `low` risk vendor.
  - `human_review`: Minor/medium discrepancies, missing PO, medium/high risk vendor, or `confidence_score < 0.95`.
  - `auto_reject`: Confirmed duplicate invoice or critical financial discrepancy exceeding 10% of PO total.

---

## Automated Evals Suite (Golden Dataset Benchmark)

LedgerGuard AI ships with an automated **18-PDF Golden Dataset** (`apps/ai-engine/evals/`) covering clean invoices, unit price inflation, phantom items, quantity overruns, tax/arithmetic mismatches, missing POs, and duplicate invoices.

| Metric | Latest Score | CI Gate |
| :--- | :---: | :---: |
| **Schema Adherence Rate** | **100.00%** | `>= 99.0%` |
| **Discrepancy Recall** | **100.00%** | `>= 95.0%` |
| **False Positive Rate** | **0.00%** | `<= 5.0%` |
| **Decision Accuracy** | **100.00%** | `>= 95.0%` |
| **Evidence Grounding (Non-Hallucination)** | **100.00%** | `100.0%` |

Reproduce locally or inspect the full breakdown in [`apps/ai-engine/evals/eval_report.md`](apps/ai-engine/evals/eval_report.md):
```bash
cd apps/ai-engine && python evals/run_evals.py
```

---

## Repository Structure (Monorepo)

```text
ledgerguard-ai/
├── apps/
│   ├── erp-api/laravel/     # Core ERP, Queues, Tool API & Idempotent Webhooks (PHP 8.3 / Laravel 11)
│   └── ai-engine/           # FastAPI Audit Service, ERP Tools, LLM Fallback & Evals (Python 3.12)
├── storage/invoices/        # Shared invoice PDF storage volume
├── docker-compose.yml       # MySQL 8, Redis 7, and AI Engine orchestration
└── .github/workflows/ci.yml # Automated PHPUnit 11 + Pytest CI pipeline
```

---

## Quick Start

### 1. Core ERP (Laravel 11)
```bash
cd apps/erp-api/laravel
cp .env.example .env
composer install
php artisan migrate --seed
php artisan test
php artisan serve --port=8000
```

### 2. AI Audit Engine (FastAPI)
```bash
cd apps/ai-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
uvicorn app.main:app --port 8001 --reload
```

### 3. Docker Infrastructure
```bash
cp .env.example .env
docker compose up -d --build
```
