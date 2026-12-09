# Database contracts (index)

**Canonical schema:** [DATABASE_SCHEMA.md](../DATABASE_SCHEMA.md)

## Migration ownership

| Owner | Artifact |
|-------|----------|
| T-001 | Alembic env, runs migrations |
| T-002 | `backend/app/models/**`, `backend/alembic/versions/*_initial.py` |

## Evidence integrity

| Rule | Detail |
|------|--------|
| Verification | Only `POST /profile/verify`; not on create/patch schemas |
| `evidence_mappings` | Nullable FK columns + CHECK one FK; JSON `evidence_id` is whichever FK is set |
| `requirement_matches` | UNIQUE (`job_requirement_id`); includes `match_category`, `explanation` |

## Scores

`evaluation_reports.score_value` nullable for ATS until PDF exists.

## Audit

Column **`event_data`**, not `metadata`.

## Vector

`vector(1536)` on bullets, achievements, job_requirements.

## Storage

`/data/storage/{user_id}/` — not `backend/storage`.