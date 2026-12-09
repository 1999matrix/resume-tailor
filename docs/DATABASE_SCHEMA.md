# Database schema (canonical)

PostgreSQL **16**, Docker image **`pgvector/pgvector:pg16`**, extension **pgvector**. All primary keys: **UUID** (`gen_random_uuid()`). Every user-owned row includes **`user_id UUID NOT NULL`** → `users.id` ON DELETE CASCADE.

Embedding dimension: **1536** (`vector(1536)`).

The `CREATE TYPE` blocks below name the allowed string values. The migration stores them as `VARCHAR`, not Postgres enum types. Do not add a second enum migration unless a later revision replaces those columns.

File storage path in containers: **`/data/storage/{user_id}/...`** (not under `backend/`; not static-served).

## Enums

```sql
CREATE TYPE verification_status AS ENUM ('pending', 'unverified', 'verified', 'rejected');
CREATE TYPE work_experience_type AS ENUM ('full_time', 'part_time', 'contract', 'internship', 'freelance');
CREATE TYPE requirement_importance AS ENUM ('must', 'should', 'nice');
CREATE TYPE match_category AS ENUM ('direct', 'transferable', 'partial', 'none');
CREATE TYPE optimization_run_status AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');
CREATE TYPE resume_version_status AS ENUM ('draft', 'pending_approval', 'approved', 'archived');
CREATE TYPE application_status AS ENUM ('saved', 'applied', 'interview', 'offer', 'rejected', 'withdrawn');
CREATE TYPE score_type AS ENUM ('requirement_match', 'evidence_coverage', 'ats_compatibility');
CREATE TYPE audit_action AS ENUM ('create', 'update', 'delete', 'approve', 'reject', 'render', 'login');
```

## users

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| email | VARCHAR(320) | NOT NULL | stored **lowercased**; UNIQUE |
| password_hash | VARCHAR(255) | NOT NULL | bcrypt |
| is_active | BOOLEAN | NOT NULL | DEFAULT true |
| created_at | TIMESTAMPTZ | NOT NULL | DEFAULT now() |
| updated_at | TIMESTAMPTZ | NOT NULL | DEFAULT now() |

## refresh_tokens

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | FK → users ON DELETE CASCADE |
| token_hash | VARCHAR(255) | NOT NULL | UNIQUE |
| expires_at | TIMESTAMPTZ | NOT NULL | |
| created_at | TIMESTAMPTZ | NOT NULL | DEFAULT now() |
| revoked_at | TIMESTAMPTZ | NULL | |

Refresh delivered via **HttpOnly cookie** only (not JSON). See API doc.

## user_profiles

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | FK → users, UNIQUE |
| full_name | VARCHAR(255) | NOT NULL | created at register from email local-part |
| headline | VARCHAR(500) | NULL | |
| summary | TEXT | NULL | |
| location | VARCHAR(255) | NULL | |
| phone | VARCHAR(50) | NULL | |
| linkedin_url | VARCHAR(500) | NULL | |
| website_url | VARCHAR(500) | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL | |

## work_experiences

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | FK → users |
| company_name | VARCHAR(255) | NOT NULL | |
| title | VARCHAR(255) | NOT NULL | |
| experience_type | work_experience_type | NOT NULL | DEFAULT full_time |
| location | VARCHAR(255) | NULL | |
| start_date | DATE | NOT NULL | |
| end_date | DATE | NULL | |
| is_current | BOOLEAN | NOT NULL | DEFAULT false |
| verification_status | verification_status | NOT NULL | DEFAULT pending; **not client-writable on create/patch** |
| source_document_id | UUID | NULL | FK → source_documents |
| sort_order | INTEGER | NOT NULL | DEFAULT 0 |
| created_at | TIMESTAMPTZ | NOT NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL | |

## experience_bullets

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | FK → users |
| work_experience_id | UUID | NOT NULL | FK → work_experiences ON DELETE CASCADE |
| content | TEXT | NOT NULL | |
| technologies | TEXT[] | NOT NULL | DEFAULT '{}' |
| verification_status | verification_status | NOT NULL | DEFAULT pending; server-only except via verify endpoint |
| embedding | vector(1536) | NULL | |
| sort_order | INTEGER | NOT NULL | DEFAULT 0 |
| created_at | TIMESTAMPTZ | NOT NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL | |

## projects

(same pattern as before — verification server-controlled)

## project_bullets

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| project_id | UUID | NOT NULL | FK → projects ON DELETE CASCADE |
| content | TEXT | NOT NULL | |
| technologies | TEXT[] | NOT NULL | DEFAULT '{}' |
| verification_status | verification_status | NOT NULL | DEFAULT pending |
| embedding | vector(1536) | NULL | |
| sort_order | INTEGER | NOT NULL | DEFAULT 0 |
| created_at | TIMESTAMPTZ | NOT NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL | |

## skills, profile_skills, education, certifications, achievements

As Phase 1; `verification_status` not accepted on client write schemas. `profile_skills` stays user-scoped (no global skill catalog).

## source_documents

`storage_path` under `/data/storage/{user_id}/...`.

## job_descriptions, job_requirements

Unchanged core; requirements editable via API until re-analyze with `replace: true`.

## requirement_matches

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| job_requirement_id | UUID | NOT NULL | FK → job_requirements ON DELETE CASCADE |
| match_category | match_category | NOT NULL | |
| match_score | NUMERIC(5,4) | NOT NULL | 0–1; debug similarity |
| match_method | VARCHAR(32) | NOT NULL | embedding, keyword, hybrid |
| explanation | TEXT | NOT NULL | |
| created_at | TIMESTAMPTZ | NOT NULL | |

**UNIQUE (`job_requirement_id`)** — one current match per requirement. Re-match deletes prior match + evidence rows for that requirement.

No `optimization_run_id` on this table.

## evidence_mappings

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| requirement_match_id | UUID | NOT NULL | FK → requirement_matches ON DELETE CASCADE |
| evidence_type | VARCHAR(32) | NOT NULL | |
| experience_bullet_id | UUID | NULL | FK → experience_bullets |
| project_bullet_id | UUID | NULL | FK → project_bullets |
| achievement_id | UUID | NULL | FK → achievements |
| skill_id | UUID | NULL | FK → skills |
| education_id | UUID | NULL | FK → education |
| certification_id | UUID | NULL | FK → certifications |
| relevance_score | NUMERIC(5,4) | NOT NULL | |
| created_at | TIMESTAMPTZ | NOT NULL | |

**CHECK:** exactly one FK column is non-null and matches `evidence_type`. No bare `evidence_id` column.

## optimization_runs

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| job_description_id | UUID | NOT NULL | FK → job_descriptions |
| status | optimization_run_status | NOT NULL | DEFAULT pending |
| model_profile | VARCHAR(120) | NULL | |
| prompt_version | VARCHAR(32) | NOT NULL | |
| error_message | TEXT | NULL | |
| started_at | TIMESTAMPTZ | NULL | |
| completed_at | TIMESTAMPTZ | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL | |

## resume_versions, resume_sections

Unchanged from Phase 1 core.

## resume_bullets

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| resume_section_id | UUID | NOT NULL | FK → resume_sections ON DELETE CASCADE |
| content | TEXT | NOT NULL | proposed wording |
| source_content | TEXT | NOT NULL | verbatim source bullet |
| change_reason | TEXT | NOT NULL | |
| keywords | TEXT[] | NOT NULL | DEFAULT '{}' |
| validation_status | VARCHAR(32) | NOT NULL | `passed` or `failed` |
| approval_status | VARCHAR(32) | NOT NULL | pending, approved, rejected |
| evidence_ids | UUID[] | NOT NULL | verified evidence |
| sort_order | INTEGER | NOT NULL | DEFAULT 0 |
| created_at | TIMESTAMPTZ | NOT NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL | |

Reject approval when `validation_status = failed`.

## evaluation_reports

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| resume_version_id | UUID | NOT NULL | FK → resume_versions ON DELETE CASCADE |
| score_type | score_type | NOT NULL | |
| score_value | SMALLINT | NULL | 0–100; **NULL for ATS until PDF exists** |
| breakdown | JSONB | NOT NULL | DEFAULT '{}' |
| created_at | TIMESTAMPTZ | NOT NULL | |

Unique: `(resume_version_id, score_type)`.

## llm_usage_logs

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | UUID | PK | |
| user_id | UUID | NOT NULL | |
| provider | VARCHAR(32) | NOT NULL | |
| operation | VARCHAR(64) | NOT NULL | |
| model | VARCHAR(120) | NULL | |
| prompt_version | VARCHAR(32) | NOT NULL | |
| prompt_tokens | INTEGER | NULL | |
| completion_tokens | INTEGER | NULL | |
| total_tokens | INTEGER | NULL | |
| cost_usd | NUMERIC(12,6) | NULL | null if price unknown |
| latency_ms | INTEGER | NULL | |
| optimization_run_id | UUID | NULL | FK → optimization_runs |
| created_at | TIMESTAMPTZ | NOT NULL | |

## application_tracker, resume_templates, audit_logs

`resume_templates` partial uniques:

- `UNIQUE (slug) WHERE user_id IS NULL`
- `UNIQUE (user_id, slug) WHERE user_id IS NOT NULL`

`audit_logs`:

| Column | Type | Null | Notes |
|--------|------|------|-------|
| event_data | JSONB | NOT NULL | DEFAULT '{}' — **not** named `metadata` (SQLAlchemy conflict) |

## Cross-cutting rules

1. `verification_status` only writable via `POST /profile/verify` (not create/patch bodies).
2. Match re-run: delete existing `requirement_matches` + `evidence_mappings` per requirement, then insert.
3. Internships: `work_experiences.experience_type = 'internship'`.