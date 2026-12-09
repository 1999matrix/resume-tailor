# Blockers

## Phase 1

Resolved via Grok review amendments to canonical docs.

## Phase 2 decisions (locked)

| ID | Decision | Default |
|----|----------|---------|
| B-01 | File storage | **`/data/storage/{user_id}/`** on Docker volume; authenticated download routes only |
| B-02 | Token TTL | Access 60m, refresh 7d (`.env.example`) |
| B-03 | CORS | `http://localhost:5173`, credentials true |
| B-04 | AI provider | `AI_PROVIDER=mock` |
| B-05 | Password | Min 8 chars |
| B-07 | Email | Lowercase stored; `EMAIL_EXISTS` on case-variant |
| B-08 | Refresh transport | **HttpOnly cookie** `refresh_token`, path `/api/v1/auth`; **not** in JSON body; `refresh_tokens` table with hashed opaque tokens |

## Test environment

| Blocker | Impact | Resolution |
|---------|--------|------------|
| Docker daemon not running (2025-12-09 local) | `docker compose` and pytest integration tests cannot run against pgvector DB | Start Docker Desktop, then `docker compose up -d db`, `cd backend && alembic upgrade head && pytest` |

## Non-blocking

HNSW index Phase 4+; async PDF Phase 6+; Grok reviews in `docs/agent-reviews/`.