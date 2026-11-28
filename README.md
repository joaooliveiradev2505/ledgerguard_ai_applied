# LedgerGuard AI

Hybrid Enterprise ERP & Applied AI Invoice Auditing System (Two-Way / Three-Way Matching).

## Architecture

- `apps/erp-api`: Core ERP & Orchestrator (PHP 8.3, Laravel 11, MySQL 8, Redis, Vue 3 + Pinia + Tailwind).
- `apps/ai-engine`: AI Audit Engine (Python 3.12, FastAPI, Pydantic v2, PyMuPDF, OpenAI/Anthropic SDK, Evals Suite).

## Quick Start

```bash
cp .env.example .env
docker compose up -d --build
```
