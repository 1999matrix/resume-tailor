# Resume Tailor — setup and use

This is the only setup and usage guide for this project. The app stores a career profile, compares it with a job description, and drafts resume bullets from verified evidence. It does not invent employers, dates, skills, or numbers.

## What you need

| Tool | Required for |
|---|---|
| Docker Desktop | Database, API, and the website together |
| A browser | Using the app at `http://localhost:5173` |
| `pdflatex` on the API machine | PDF download. Without it, the `.tex` file is still saved and render returns `RENDER_UNAVAILABLE` |
| `pdftotext` (Poppler) | ATS text extraction. Without it, the ATS score stays empty |
| `OPENAI_API_KEY` | Live model calls. Leave this unset to use the built-in mock analyzer |

The mock analyzer does not call the internet. It turns job-description lines into requirements and ignores lines that tell the model to ignore its instructions.

## 1. Configure

From the project folder:

```powershell
copy .env.example .env
```

Open `.env` and change `JWT_SECRET` before anyone else can reach the machine. `change-me` is only for a private laptop.

Leave these as they are for a first run:

| Variable | Meaning |
|---|---|
| `AI_PROVIDER=mock` | No OpenAI account needed |
| `COOKIE_SECURE=false` | Required for `http://localhost` |
| `CORS_ORIGINS=http://localhost:5173` | The website origin |
| `DATABASE_URL` | Used by tests on the host. Docker overrides this for the API container and points it at the `db` service |

To use OpenAI later, set `AI_PROVIDER=openai` and `OPENAI_API_KEY` in `.env`, then restart the API. If the key is missing, analyze returns `LLM_ERROR`.

## 2. Start

Docker Desktop must be running.

```powershell
docker compose up --build
```

Wait until the API log shows the migration finished and Uvicorn is listening. Then open:

| URL | What it is |
|---|---|
| http://localhost:5173 | Website |
| http://localhost:8000/docs | API reference (Swagger) |
| http://localhost:8000/health | `database` should be `ok` |

Stop with Ctrl+C. Data stays in the Docker volumes `pgdata` and `storage`.

The first start builds the Postgres image (`pgvector/pgvector:pg16`), applies the database migration, and installs frontend packages. That can take several minutes.

## 3. Use the website

Sign-in keeps the access token in memory and the refresh token in an HttpOnly cookie. A full browser restart may ask you to sign in again.

### Register and sign in

1. Open http://localhost:5173/register
2. Use an email and a password of at least 8 characters.
3. Sign in at http://localhost:5173/login
4. The dashboard links to **Master profile**, **Job descriptions**, and **Applications**.

The same email with different capitalization is one account.

### Master profile

Open **Master profile**.

1. Save your name, headline, summary, location, phone, and links.
2. Add a job: company, title, start date (`YYYY-MM-DD`), and type (`full_time`, `part_time`, `contract`, `internship`, or `freelance`).
3. Add a bullet on that latest job. The bullet starts as `pending`.
4. Add skills the same way. They also start as `pending`.
5. Optional: upload a `.txt`, `.pdf`, or `.docx` file up to 10 MB. The file is stored and the text is extracted. Nothing from the file is added to the profile until you type it in and verify it.

The **Verify** button on a job marks that job record only. Matching uses **verified bullets and verified skills**, not the job row by itself. After you add a bullet or skill, verify it with Swagger (`POST /api/v1/profile/verify`):

```json
{
  "entity_type": "experience_bullet",
  "entity_id": "paste-the-bullet-uuid",
  "verification_status": "verified"
}
```

`entity_type` may also be `skill`, `project_bullet`, `project`, `education`, `certification`, `achievement`, or `work_experience`. Get the bullet id from `GET /api/v1/profile/work-experiences/{id}/bullets`.

Projects, education, certifications, and achievements have API routes and are not on the profile page yet.

### Job description

Open **Job descriptions**.

1. Paste the job text. Title and company are optional.
2. Click **Analyze**. The mock provider splits the text into requirements, then the page runs matching and shows three scores.
3. Click **Analyze** again on the same job only after you mean to replace requirements. A second analyze without replace returns `REQUIREMENTS_EXIST`.

Scores are internal heuristics, not a vendor ATS score.

| Score | Meaning |
|---|---|
| Requirement match | How strong the verified evidence is. Direct = 1, transferable = 0.6, partial = 0.35, none = 0, weighted by must / should / nice |
| Evidence coverage | How much of the job text has verified support. A partial match counts as half. An empty match counts as zero |
| ATS | Blank until a PDF exists |

Only rows you marked `verified` are eligible. Unverified bullets are ignored.

### Resume bullets

The **Optimize** box asks for a `resume_template_id`. The database has no template until you insert the classic one. In a shell attached to the database:

```powershell
docker compose exec db psql -U resume -d resume_tailor -c "INSERT INTO resume_templates (id, name, slug, jinja_path, engine, is_active) VALUES (gen_random_uuid(), 'Classic', 'classic', 'backend/app/resume/templates/classic.tex.j2', 'pdflatex', true) RETURNING id;"
```

Paste that UUID into the Optimize field and click **Generate resume bullets**.

Each bullet shows the proposed text, why it changed, and `validation_status`. A bullet that adds a number or a skill that is not in your verified evidence stays `failed` and cannot be approved. Approve the ones that passed. Reject or leave the rest pending. Submitting the version for render is `POST /api/v1/resume-versions/{id}/submit-approval` in Swagger. That call fails with `PENDING_BULLETS` while any bullet is still pending.

### PDF and ATS

`POST /api/v1/resume-versions/{id}/render` runs only after the version is `approved`. It writes a `.tex` file. If `pdflatex` is installed in the API container, it also writes a PDF (`-no-shell-escape`). This image does not install TeX, so render returns `RENDER_UNAVAILABLE` and `GET .../download/tex` still returns the source.

`GET /api/v1/resume-versions/{id}/ats-report` checks the PDF text when `pdftotext` exists. It does not promise that a real applicant tracking system will accept the file.

### Applications

Open **Applications**. Paste the job-description UUID from the analyze flow, optionally the resume-version UUID, a status (`saved`, `applied`, `interview`, `offer`, `rejected`, `withdrawn`), and a note. The page lists what you saved and can change the status or delete the row.

## 4. Tests

Unit tests do not need Docker. From `backend`:

```powershell
python -m pip install -r requirements.txt
python -m pytest tests/test_profile_unit.py tests/test_scores_unit.py tests/test_guard_unit.py tests/test_latex_unit.py tests/test_ats_unit.py -q
```

The rest of the suite talks to Postgres. Start the database, migrate, then run everything:

```powershell
docker compose up -d db
cd backend
alembic upgrade head
python -m pytest -q
```

`DATABASE_URL` in `.env` must match the published database (`localhost:5432`, user `resume`, database `resume_tailor`). Run Alembic from the `backend` folder so it sees `alembic.ini`.

## 5. Run without Docker (API and website only)

You still need a Postgres 16 server with the `vector` extension. Then, in two terminals:

```powershell
cd backend
python -m pip install -r requirements.txt
alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
cd frontend
npm install
npm run dev
```

Create the `STORAGE_ROOT` folder first, or uploads fail. On Windows, set `STORAGE_ROOT` in `.env` to a real path such as `C:\resume-tailor-storage`. The Docker setup uses `/data/storage` inside the container.

## Limits

- Default AI is the mock provider. It is deterministic and local. It is not a hosted model.
- The API container does not include `pdflatex` or `pdftotext`.
- Login is limited to 10 attempts per minute per client address.
- Do not commit `.env`. It is listed in `.gitignore`.
- Deeper API field lists live in `docs/API_DOCUMENTATION.md`. Swagger at `/docs` is the live contract.
