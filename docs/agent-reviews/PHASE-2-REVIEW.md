# Phase 2 review — Grok 4.7

Reviewed the foundation [Composer 2.5](1dcc562b-f29c-4ca6-8095-70d236c84c68) added after `docs/agent-reviews/PHASE-1-REVIEW.md`. Docker Desktop is not installed on this machine, so Postgres, Alembic, auth cookies, and the login screen were not executed. `pytest` as run by Composer: 1 passed (`audit_logs.event_data`), 7 skipped.

## Accepted

- Refresh token is an HttpOnly cookie. Login JSON has no `refresh_token`. Frontend keeps the access token in a module variable.
- PyJWT + bcrypt. Register lowercases email, creates `user_profiles`, password minimum 8.
- `audit_logs.event_data`. Evidence mappings use real foreign keys and a single-FK check. Match rows are unique per requirement.
- Resume bullet provenance columns, `technologies`, `cost_usd`, `prompt_version`, nullable ATS `score_value` are on the models.
- API image does not install TeX. Storage volume is `/data/storage`. Compose uses `pgvector/pgvector:pg16`.
- Profile read is scoped with `user_id` from the token.
- No OpenAI client and no claim that matching or PDF generation works.

## Fix before Phase 3

| Severity | Issue |
|----------|--------|
| P1 | `docs/DATABASE_SCHEMA.md` still opens with `CREATE TYPE ... AS ENUM`. Models and `20250309_initial.py` use `VARCHAR`. The migration will not create those enum types. Keep VARCHAR (simpler) and delete the enum DDL from the doc so the next phase does not add a second type system. |
| P1 | Fixed: `rate_limit.py` now uses `request.client.host` only. `X-Forwarded-For` was a client-controlled bypass of the 10/minute login cap. |
| P1 | No repo `.gitignore` was present, so a future `.env` could be committed. A root `.gitignore` now ignores `.env`. `JWT_SECRET=change-me` is fine only on localhost. |
| P2 | Most foreign keys have no index. Add `user_id` indexes when profile queries land, not before. |
| P2 | Alembic upgrade calls `Base.metadata.create_all`. It matches the models today and will not diff later column changes. Next schema change needs a real Alembic revision, not another `create_all`. |
| P2 | Architecture text states both `support = 1` and `support = 0.5` for `partial`. Implement partial as 0.5 only. |

## Not verified

Register, login, refresh rotation, logout, case-insensitive duplicate email, and the React shell. Start Docker, then:

```bash
docker compose up -d db
cd backend && alembic upgrade head && pytest -q
```

Phase 3 (profile editor and document import) should wait until that pytest run is green.
