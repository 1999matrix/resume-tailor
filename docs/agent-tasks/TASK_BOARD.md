# Task board

Statuses: `TODO` | `IN_PROGRESS` | `DONE` | `BLOCKED`  
Owners: **Composer** (implement), **Grok** (review only)

---

## Phase 2 — Foundation

### T-001 — Monorepo skeleton, Docker, DB, auth

| Field | Value |
|-------|-------|
| Description | Scaffold backend FastAPI app, frontend Vite React JS, Docker Compose (`pgvector/pgvector:pg16`), Alembic **env only** (runs T-002 migration), JWT auth (PyJWT+bcrypt, refresh cookie), health, pytest smoke tests |
| Owner | Composer |
| Dependencies | Phase 1 docs (Grok-amended) |
| Files owned | `docker-compose.yml`, `.env.example`, `backend/app/**` except `models/**`, `backend/alembic/env.py`, `backend/alembic.ini`, `backend/tests/**`, `backend/requirements.txt`, `frontend/**`, `backend/Dockerfile`, `frontend/Dockerfile` |
| Does **not** own | `backend/app/models/**`, `backend/alembic/versions/*_initial.py` (T-002) |
| Expected output | Running stack; register/login; OpenAPI at `/docs` |
| Acceptance criteria | `docker compose up --build` succeeds; `pytest` passes with compose DB; Swagger auth routes |
| Status | DONE |

### T-002 — Shared models migration (all tables)

| Field | Value |
|-------|-------|
| Description | SQLAlchemy 2 models for every table; single Alembic revision: extension vector, enums, FKs, CHECK on evidence_mappings, partial unique on resume_templates |
| Owner | Composer |
| Dependencies | T-001 alembic env |
| Files owned | `backend/app/models/**`, `backend/alembic/versions/*_initial.py` |
| Expected output | All minimum table names; `audit_logs.event_data`; amended match/evidence tables |
| Acceptance criteria | Migration applies on pgvector image; model import test passes |
| Status | DONE |

### T-003 — API middleware, errors, rate limit stub

| Field | Value |
|-------|-------|
| Description | Uniform `{detail, code}` errors; CORS for Vite dev; in-process rate limit on `/auth/*` |
| Owner | Composer |
| Dependencies | T-001 |
| Files owned | `backend/app/core/exceptions.py`, `backend/app/core/rate_limit.py`, `backend/app/main.py` (middleware hooks) |
| Expected output | 429 `RATE_LIMITED` on burst login |
| Acceptance criteria | Tests cover error shape; ARCHITECTURE security section honored |
| Status | DONE |

### T-004 — Frontend auth shell

| Field | Value |
|-------|-------|
| Description | React Router, login/register pages, Axios interceptor for bearer token, protected layout |
| Owner | Composer |
| Dependencies | T-001 |
| Files owned | `frontend/src/routes/**`, `frontend/src/pages/Login.jsx`, `frontend/src/pages/Register.jsx`, `frontend/src/components/Layout.jsx` |
| Expected output | User can log in against real API |
| Acceptance criteria | Token stored per agreed pattern; `/auth/me` loads profile shell |
| Status | DONE |

---

## Phase 3 — Master profile

### T-005 — Profile service + API (user_profiles, work, bullets)

| Field | Value |
|-------|-------|
| Description | Profile CRUD, work experiences including `internship` type, experience bullets; user scoping |
| Owner | Composer |
| Dependencies | T-002, T-003 |
| Files owned | `backend/app/services/profile.py`, `backend/app/api/v1/profile.py`, `backend/app/schemas/profile.py` |
| Expected output | Routes in API_CONTRACTS profile section (work + bullets) |
| Acceptance criteria | pytest API tests; 404 on other user's ids; list `{items, total}` |
| Status | TODO |

### T-006 — Profile API (projects, skills, education, certs, achievements)

| Field | Value |
|-------|-------|
| Description | Remaining profile entities + `POST /profile/verify` |
| Owner | Composer |
| Dependencies | T-005 |
| Files owned | `backend/app/services/profile_extended.py` or extend `profile.py`, `backend/app/api/v1/profile_entities.py`, related schemas |
| Expected output | Full profile API surface for static career data |
| Acceptance criteria | `verification_status` transitions; unverified cannot be forced to verified without endpoint |
| Status | TODO |

### T-007 — Document upload and parse

| Field | Value |
|-------|-------|
| Description | Multipart upload, store file, extract text (pypdf/python-docx); `parse_status`; no auto-verify |
| Owner | Composer |
| Dependencies | T-002 |
| Files owned | `backend/app/services/documents.py`, `backend/app/api/v1/documents.py`, `backend/app/schemas/documents.py` |
| Expected output | POST `/documents/upload` per API doc |
| Acceptance criteria | 10MB limit; 415 on bad type; extracted text not written to verified bullets automatically |
| Status | TODO |

### T-008 — Frontend profile UI

| Field | Value |
|-------|-------|
| Description | Tailwind pages to edit profile, work/bullets, projects, skills, education; verify toggles |
| Owner | Composer |
| Dependencies | T-005, T-006, T-004 |
| Files owned | `frontend/src/pages/Profile/**`, `frontend/src/components/profile/**`, `frontend/src/api/profile.js` |
| Expected output | End-user can maintain master career profile |
| Acceptance criteria | Lucide icons; no Mantine; CRUD matches API |
| Status | TODO |

### T-009 — Profile pytest suite

| Field | Value |
|-------|-------|
| Description | Integration tests for profile + documents |
| Owner | Composer |
| Dependencies | T-005, T-006, T-007 |
| Files owned | `backend/tests/test_profile.py`, `backend/tests/test_documents.py` |
| Expected output | CI-ready pytest coverage for Phase 3 |
| Acceptance criteria | Evidence scoping tests; upload edge cases |
| Status | TODO |

---

## Later phases (epics only)

| Epic | Phase | Notes |
|------|-------|-------|
| E-10 JD CRUD + analyze | 4 | `job_descriptions`, LLM extract, `llm_usage_logs` |
| E-11 Embed + match + scores | 4 | pgvector, requirement_matches, evidence_mappings |
| E-12 Optimize + approval | 5 | optimization_runs, resume_bullets citation enforcement |
| E-13 LaTeX render + download | 6 | resume_templates, Jinja2, pdflatex |
| E-14 ATS parse report | 6 | evaluation_reports, pdftotext |
| E-15 Applications + usage UI | 7 | application_tracker, usage endpoint FE |
| E-16 Playwright + audit | 8 | audit_logs, E2E tailor path |

No subtasks until Phase 4 planning after Phase 3 DONE.