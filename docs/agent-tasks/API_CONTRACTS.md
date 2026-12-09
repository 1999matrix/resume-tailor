# API contracts (route index)

**Canonical spec:** [API_DOCUMENTATION.md](../API_DOCUMENTATION.md)

Swagger/OpenAPI will be generated from FastAPI in Phase 2; this index must stay aligned with the canonical doc.

## Conventions

| Item | Rule |
|------|------|
| Prefix | `/api/v1` |
| Lists | `{ "items", "total" }` |
| Errors | `{ "detail", "code" }` |
| Auth | Bearer JWT for access; refresh **HttpOnly cookie** on `/api/v1/auth` only |

## Route index

### Auth

| Method | Path | Doc section |
|--------|------|-------------|
| POST | `/auth/register` | Auth |
| POST | `/auth/login` | Auth |
| POST | `/auth/refresh` | Auth |
| POST | `/auth/logout` | Auth |
| GET | `/auth/me` | Auth |

### Profile

| Method | Path |
|--------|------|
| GET, PUT | `/profile` |
| GET, POST | `/profile/work-experiences` |
| GET, PATCH, DELETE | `/profile/work-experiences/{id}` |
| GET, POST | `/profile/work-experiences/{work_experience_id}/bullets` |
| PATCH, DELETE | `/profile/bullets/experience/{id}` |
| GET, POST | `/profile/projects` |
| GET, PATCH, DELETE | `/profile/projects/{id}` |
| GET, POST | `/profile/projects/{project_id}/bullets` |
| PATCH, DELETE | `/profile/bullets/project/{id}` |
| GET, POST, PATCH, DELETE | `/profile/skills`, `/profile/skills/{id}` |
| PUT | `/profile/skills/{id}/link` |
| CRUD | `/profile/education`, `/profile/certifications`, `/profile/achievements` |
| POST | `/profile/verify` |

### Documents

| Method | Path |
|--------|------|
| POST | `/documents/upload` |
| GET | `/documents` |
| GET | `/documents/{id}` |

### Job descriptions & pipeline

| Method | Path |
|--------|------|
| GET, POST | `/job-descriptions` |
| GET, PATCH, DELETE | `/job-descriptions/{id}` |
| POST | `/job-descriptions/{id}/analyze` (sync 200; `replace`; 409 `REQUIREMENTS_EXIST`) |
| GET | `/job-descriptions/{id}/requirements` |
| PATCH, DELETE | `/job-descriptions/{id}/requirements/{req_id}` |
| POST | `/job-descriptions/{id}/match` (no `match_threshold`; includes `match_category`, `explanation`, `missing`) |
| GET | `/job-descriptions/{id}/scores` |
| POST | `/job-descriptions/{id}/optimize` |

### Resume versions

| Method | Path |
|--------|------|
| GET | `/resume-versions/{id}` |
| POST | `/resume-versions/{id}/bullets/{bullet_id}/approve` |
| POST | `/resume-versions/{id}/bullets/{bullet_id}/reject` |
| POST | `/resume-versions/{id}/submit-approval` |
| POST | `/resume-versions/{id}/render` |
| GET | `/resume-versions/{id}/download/pdf` |
| GET | `/resume-versions/{id}/download/tex` |
| GET | `/resume-versions/{id}/ats-report` |

### Applications & usage

| Method | Path |
|--------|------|
| GET, POST | `/applications` |
| PATCH, DELETE | `/applications/{id}` |
| GET | `/usage/llm` |

### Ops

| Method | Path |
|--------|------|
| GET | `/health` |

## Contract rules for implementers

1. Routers are thin; no prompts in `api/`.
2. Response models must match Pydantic schemas in `backend/app/schemas/`.
3. Any new route: update API_DOCUMENTATION.md first, then this index, then implement.
4. User scope: path/body IDs validated to belong to JWT user.