# Master plan — Resume Tailor

| Role | Agent |
|------|--------|
| Implementation | Composer 2.5 |
| Review | Grok 4.7 (`docs/agent-reviews/` only) |

## Phases

| Phase | Name | Complexity | Reason | Owner | Completion criterion | Status |
|-------|------|------------|--------|-------|----------------------|--------|
| 1 | Documentation & contracts | Small | Markdown only, no runtime | Composer | Canonical docs match Grok PHASE-1-REVIEW amendments | **DONE** (after review patches) |
| 2 | Foundation | Large | Docker, DB, auth, app skeleton, Alembic, pytest harness | Composer | `docker compose up` brings API + Postgres; register/login; health; migrations apply; pytest green with DB | IN_PROGRESS (code landed; DB tests need Docker) |
| 3 | Master profile | Medium | CRUD + verification + import parse; no tailoring | Composer | Profile APIs + FE screens for experiences/bullets/skills/education; tests | TODO |
| 4 | JD extract & match | Medium | LLM extract, embeddings, match service | Composer | Analyze/match/scores endpoints with Mock + OpenAI | TODO |
| 5 | Optimize & approval | Large | Evidence-bound rephrase, approve gate | Composer | Optimize + bullet approval; rejection of bad evidence ids | TODO |
| 6 | LaTeX & ATS | Medium | Templates, compile, pdftotext, heuristic ATS report | Composer | Render PDF/TEX + ats-report | TODO |
| 7 | Applications & usage | Small | Tracker + LLM usage read | Composer | Application CRUD + usage dashboard API | TODO |
| 8 | E2E hardening | Medium | Playwright, polish, rate limits, audit | Composer | Playwright happy path; Grok review sign-off | TODO |

## Phase dependencies

```
1 → 2 → 3 → 4 → 5 → 6 → 7 → 8
         └──────────────┴── (6 needs approved resume from 5)
```

## Out of scope (all phases unless brief changes)

- Microservices, Kafka, Redis, Celery, BullMQ, LangChain
- Mantine, TypeScript frontend
- Anthropic/Gemini provider classes (extension points only)
- Vendor ATS score claims

## Phase 1 deliverables (this phase)

| File | Status |
|------|--------|
| `docs/ARCHITECTURE.md` | Done |
| `docs/DATABASE_SCHEMA.md` | Done |
| `docs/API_DOCUMENTATION.md` | Done |
| `docs/agent-tasks/MASTER_PLAN.md` | Done |
| `docs/agent-tasks/TASK_BOARD.md` | Done |
| `docs/agent-tasks/API_CONTRACTS.md` | Done |
| `docs/agent-tasks/DATABASE_CONTRACTS.md` | Done |
| `docs/agent-tasks/INTEGRATION_STATUS.md` | Done |
| `docs/agent-tasks/BLOCKERS.md` | Done |

## Review gates (Grok)

| After phase | Review focus |
|-------------|--------------|
| 1 | Contract consistency (schema ↔ API ↔ architecture) |
| 2 | Security, migration correctness |
| 4–5 | Hallucination guards, evidence citation |
| 6 | LaTeX injection surface |
| 8 | E2E + production readiness |