# API documentation (canonical)

Base URL: `/api/v1`  
Protected routes: `Authorization: Bearer <access_token>`

Refresh token: **HttpOnly** cookie `refresh_token`, `SameSite=Lax`, `Path=/api/v1/auth`, `Secure` when `COOKIE_SECURE=true`. **Never** in JSON responses. Login/register responses: `{ "access_token", "token_type", "expires_in" }` only.

CORS: configured origins, `allow_credentials=true`.

## Error shape

```json
{ "detail": "Human-readable message", "code": "SNAKE_CASE_CODE" }
```

Validation: `code`: `VALIDATION_ERROR`.

## List responses

`{ "items": [], "total": 0 }`

---

## Auth

### POST `/auth/register`

Body: `{ "email": "string", "password": "string" }`  
Email stored lowercased. Creates `user_profiles` with `full_name` = email local-part.

| 201 | `{ "id": "uuid", "email": "string" }` |
| 400 | `EMAIL_EXISTS` (includes different-case duplicate) |
| 429 | `RATE_LIMITED` |

Sets refresh cookie on 201 optional — **not required** on register; login sets cookie.

### POST `/auth/login`

| 200 | `{ "access_token", "token_type": "bearer", "expires_in" }` + Set-Cookie refresh |
| 401 | `INVALID_CREDENTIALS` (same code unknown email / bad password) |
| 429 | `RATE_LIMITED` |

### POST `/auth/refresh`

Reads `refresh_token` cookie. Rotates token; old cookie invalid after success.

| 200 | New access JSON + new Set-Cookie |
| 401 | `INVALID_REFRESH_TOKEN` |

### POST `/auth/logout`

Bearer optional. Clears refresh cookie (`Max-Age=0`). Revokes DB refresh hash if cookie present.

| 204 | |

### GET `/auth/me`

| 200 | `{ "id", "email", "is_active" }` |

---

## Profile

### GET `/profile`

| 200 | `UserProfileRead` — always exists for authenticated user (created at register) |

### PUT `/profile`

Phase 3+. Phase 2: **not implemented** except read.

### Write schemas (Phase 3+)

`WorkExperienceWrite`, `BulletWrite`, etc. **omit** `verification_status`. Reads include `verification_status`.

### POST `/profile/verify`

Only path to set `verified` or `rejected`.

Body: `{ "entity_type", "entity_id", "verification_status": "verified|rejected" }`

---

## Documents, job descriptions

(Phase 3+ / 4+ as before; uploads to `/data/storage/{user_id}/`)

---

## Analyze, match, scores

All **synchronous 200** in v1. No `202`.

### POST `/job-descriptions/{id}/analyze`

Body: `{ "replace": false }` default.

| 200 | `{ "requirements_count", "job_description_id" }` |
| 409 | `REQUIREMENTS_EXIST` when requirements exist and `replace` is false |
| 404 | `JOB_NOT_FOUND` |
| 502 | `LLM_ERROR` |
| 503 | `LLM_TIMEOUT` |

First analyze inserts. `replace: true` replaces all requirements.

### GET `/job-descriptions/{id}/requirements`

List `{ items, total }`.

### PATCH `/job-descriptions/{id}/requirements/{req_id}`

User correction survives until re-analyze with `replace: true`.

### DELETE `/job-descriptions/{id}/requirements/{req_id}`

204.

### POST `/job-descriptions/{id}/match`

Body: `{}` — no `match_threshold`.

200:

```json
{
  "matches": [
    {
      "job_requirement_id": "uuid",
      "match_category": "direct|transferable|partial|none",
      "match_score": 0.82,
      "explanation": "string",
      "missing": false,
      "evidence": [
        { "evidence_type": "experience_bullet", "evidence_id": "uuid", "relevance_score": 0.79 }
      ]
    }
  ]
}
```

`missing: true` when `match_category` is `none`. `evidence_id` is the non-null FK target id.

### GET `/job-descriptions/{id}/scores`

```json
{
  "scores": {
    "requirement_match": { "value": 78, "breakdown": {} },
    "evidence_coverage": { "value": 65, "breakdown": {} },
    "ats_compatibility": { "value": null, "breakdown": {} }
  },
  "disclaimer": "Heuristic scores only; not a vendor ATS score."
}
```

`ats_compatibility.value` is **null** until a PDF exists for the resume version.

---

## Optimize, resume, applications, usage

Optimize/match/analyze: sync **200**; `503` `LLM_TIMEOUT`; `502` `LLM_ERROR`.

(Remaining routes unchanged from Phase 1 spec; resume bullets include provenance fields in reads.)

---

## Health

### GET `/health`

`{ "status": "ok|degraded", "database": "ok|down" }`

---

## Status codes

| Code | Usage |
|------|--------|
| 200 | Success |
| 201 | Created |
| 204 | No content |
| 401 | Auth |
| 404 | Not found |
| 409 | `REQUIREMENTS_EXIST`, `PENDING_BULLETS`, etc. |
| 413 | `FILE_TOO_LARGE` |
| 422 | Validation |
| 429 | `RATE_LIMITED` |
| 502 | `LLM_ERROR` |
| 503 | `LLM_TIMEOUT`, `RENDER_TIMEOUT` |

**No 202** in v1 pipeline.