# Integration status

Last updated: feature routes wired. Unit tests passed without Postgres. Database tests skipped (no Postgres on this machine). PDF compile not run (`pdflatex` missing).

## Module status

| Module | Path | Status | Notes |
|--------|------|--------|-------|
| FastAPI app | `backend/app/main.py` | DONE | CORS, routers |
| Auth JWT + refresh cookie | `backend/app/api/v1/auth.py`, `services/auth_service.py` | DONE | PyJWT + bcrypt |
| PostgreSQL | `backend/app/db/` | DONE | SQLAlchemy 2 |
| pgvector extension | Alembic `20250309_initial` | DONE | extension only; **no similarity queries** |
| SQLAlchemy models | `backend/app/models/entities.py` | DONE | All schema tables |
| Alembic | `backend/alembic/` | DONE | Initial revision (T-002) |
| Rate limit | `backend/app/core/rate_limit.py` | DONE | 10/min/IP register+login |
| GET /profile read | `backend/app/api/v1/profile.py` | DONE | Register creates profile |
| Profile CRUD / verify | `backend/app/api/v1/profile.py` | CODE | Unit-tested schemas; DB tests skipped |
| Document parse | `backend/app/services/documents.py` | CODE | txt/pdf/docx; DB tests skipped |
| Tailor / JD | `backend/app/api/v1/jobs.py` | CODE | Mock provider; DB tests skipped |
| AI OpenAI | `backend/app/ai/openai_provider.py` | CODE | 502 without API key; not called in tests |
| AI Mock | `backend/app/ai/mock_provider.py` | UNIT_TESTED | No network |
| LaTeX / PDF | `backend/app/resume/` | UNIT_TESTED | Escape tests passed; `pdflatex` not installed, no PDF |
| poppler pdftotext | `backend/app/resume/ats.py` | CODE | Score stays null without a PDF |
| Frontend | `frontend/src/` | BUILD_OK | `npm run build` succeeded; login not exercised in a browser |
| Docker Compose | `docker-compose.yml` | DONE | pgvector/pgvector:pg16 |
| pytest | `backend/tests/` | DONE | Requires Postgres |
| Playwright | — | NOT_STARTED | Phase 8 |

## External systems

| System | Status |
|--------|--------|
| OpenAI API | NOT_STARTED |
| LaTeX toolchain | NOT_STARTED |
| Poppler | NOT_STARTED |