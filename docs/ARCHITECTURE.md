# Architecture — Resume Tailor

Workspace root: `resume tailor app` (no nested `resume-tailor/` directory).

## Repository layout

```
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── api/v1/
│   │   ├── services/
│   │   ├── ai/
│   │   └── resume/
│   ├── alembic/
│   └── tests/
├── frontend/
│   └── src/
└── docs/
```

Tests: **`backend/tests/` only**.

## Stack

| Layer | Choice |
|-------|--------|
| DB image | `pgvector/pgvector:pg16` |
| Auth crypto | **PyJWT** + **bcrypt** (not python-jose, not passlib) |
| Refresh | HttpOnly cookie; access JWT in memory (SPA) |
| Storage | `/data/storage/{user_id}/` volume mount |

## Module dependency map

`api/` → `services/` → `models/`, `db/`, `ai/`, `resume/`. No prompts in routers. `ai/` and `resume/` do not import FastAPI.

## Heuristic scores (not vendor ATS)

Weights \(w_r\): must=3, should=2, nice=1.

### Requirement Match (RM)

| match_category | RM weight |
|----------------|-----------|
| direct | 1.0 |
| transferable | 0.6 |
| partial | 0.35 |
| none | 0 |

\[
\text{RM} = \text{round}\left(100 \times \frac{\sum_r \text{rm\_weight}(\text{category}(r)) \cdot w_r}{\sum_r w_r}\right)
\]

If no requirements, RM = 0. `match_score` stored for debugging only; not used as τ threshold in API.

### Evidence Coverage (EC)

JD support by **verified** evidence (does not use `resume_bullets`):

- `support(r) = 1` when category is `direct`, `transferable`, or `partial` **and** all mapped evidence is `verified` (for `partial`-only support use 0.5 per review: *when the only support is partial* → `support = 0.5`).
- `support(r) = 0` for `none` or unverified evidence.

Review rule: `support(r) = 1` for direct/transferable/partial with all verified; **`support(r) = 0.5` when the only support is `partial`**; else 0 for none/unverified.

\[
\text{EC} = \text{round}\left(100 \times \frac{\sum_r support(r) \cdot w_r}{\sum_r w_r}\right)
\]

If \(|R| = 0\), EC = 0.

### ATS Compatibility (AC)

Parse heuristic after PDF exists. **`score_value` NULL** until PDF; API returns `null`, not 0. Phase 6 checks: pdftotext, contact, headings, layout order, dates, keywords, pdffonts, hyphenation, blank pages, page count.

## Hallucination prevention

Verified evidence only; FK-based `evidence_mappings`; `POST /profile/verify` only writer for verification; numeric claims must appear in `source_content`; `resume_bullets.validation_status=failed` not approvable.

## Security

| Topic | Rule |
|-------|------|
| Rate limit | **10/min/IP** on register + login; in-process; not shared across API replicas |
| User scope | JWT `sub` |
| LaTeX (Phase 6) | Escape `\ { } $ & % # _ ^ ~` and newlines; `pdflatex -no-shell-escape`; user `\input{...}` must be inert literal text |
| Uploads | 10 MB; PDF/DOCX/TXT; magic-byte sniff |

## Shortcuts

Sync PDF until ~30s p95; in-process rate limit; Mock AI in dev (`AI_PROVIDER=mock`).

## Open decisions (resolved for Phase 2)

| Decision | Choice |
|----------|--------|
| Auth | PyJWT + bcrypt; refresh HttpOnly cookie |
| Postgres | pgvector/pgvector:pg16 |
| Files | `/data/storage` |