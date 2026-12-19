# HireLens AI

HireLens combines a Next.js 15 and Material UI frontend with a FastAPI application and PostgreSQL. Recruiters publish jobs, review applications and run screening. Applicants submit PDF or DOCX résumés through the public jobs page.

## Windows setup

Use PowerShell from the repository root. The verified environment uses Python 3.14.6, Node.js 24.18.0 with npm, and Docker Desktop running Linux containers. The backend requires Python 3.12 or newer. Reserve ports 5432, 8000 and 3000. The commands below run only PostgreSQL in Docker.

### 1. Install dependencies and create local configuration

Run these commands once per checkout. They preserve existing environment files. The Python packages include machine learning dependencies and can take several minutes to download.

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd ci --prefix frontend
if (!(Test-Path backend\.env)) {
    $secret = python -c "import secrets; print(secrets.token_urlsafe(48))"
    (Get-Content backend\.env.example) -replace '^JWT_SECRET_KEY=.*$', "JWT_SECRET_KEY=$secret" | Set-Content backend\.env -Encoding ascii
}
if (!(Test-Path frontend\.env.local)) {
    Copy-Item frontend\.env.example frontend\.env.local
}
```

Keep both local environment files private. For an existing setup, check that the JWT secret is random and at least 32 characters, the database URL matches the local PostgreSQL credentials, and the browser origins match the examples. The Compose database credentials are development defaults for a local machine. Changing them in Compose does not update an existing database volume.

### 2. Start the database and API

Start Docker Desktop first. On an existing installation, back up important data before migrating. Revision 0007 removes the legacy queue and membership tables.

```powershell
docker compose up -d --wait postgres
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Check [database readiness](http://localhost:8000/api/v1/ready) for `ready` and `ok`. The [interactive API docs](http://localhost:8000/docs) are available in development.

### 3. Start the frontend

In another terminal from the repository root, run

```powershell
Set-Location frontend
npm.cmd run dev -- --hostname 127.0.0.1
```

Open [localhost:3000/signup](http://localhost:3000/signup). Use localhost consistently for both browser URLs so session and CSRF cookies work. Create an organization, add a job, publish it publicly, then apply at [/jobs](http://localhost:3000/jobs). Run screening from the dashboard. Use a synthetic résumé for a trial.

Press Ctrl+C in each server terminal to stop it. From the repository root, run `docker compose stop postgres` to stop the database while keeping the volume.

## Local screening

Screening runs synchronously, including the compatibility routes named `enqueue`. Operations counts applications with and without saved results. No separate worker is needed. Scores come from the ATS pipeline. Optional language models provide narrative feedback.

The sample configuration uses lexical matching and deterministic explanations. Leave the provider keys blank and Ollama disabled for offline operation. Setting `EMBEDDINGS_ENABLED=true` may download the configured model on first use. External providers can receive redacted résumé content. Uploads are stored in `backend/storage/resumes` and parsed text in PostgreSQL. Scanned PDFs require OCR before upload. If Windows blocks PyMuPDF, the API falls back to pypdf.

## Verification

With PostgreSQL running, use a new terminal from the repository root. The smoke test requires a local database user with permission to create schemas. It runs the Alembic migration chain in an isolated schema, submits a generated DOCX, exercises authenticated routes, and rolls the transaction back.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\ruff.exe check app tests scripts/smoke_local.py alembic/env.py
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m scripts.smoke_local
Set-Location ..\frontend
npm.cmd run lint
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run build
npm.cmd start -- --hostname 127.0.0.1
```

Stop the frontend dev server before building because both modes use `.next`. The last command serves the production build on port 3000. Rebuild after changing `NEXT_PUBLIC_API_URL`.

## Local API scenarios

New access tokens and their HttpOnly cookies last 24 hours by default. Set `ACCESS_TOKEN_EXPIRE_MINUTES=1440` in `backend/.env` and restart the API to apply this to an existing checkout. Already issued tokens keep their original expiration. Refresh sessions default to seven days.

From `backend`, run `.\.venv\Scripts\python.exe -m scripts.smoke_local` for isolated coverage of every documented API operation. This includes logout and draft deletion inside a temporary schema.

For persistent demo data, run `.\.venv\Scripts\python.exe -m scripts.demo_http YOUR_LOCAL_ADMIN_UUID` with the local API on port 8000. Enter only the access token at the hidden prompt. Use a local admin account and disable external AI providers for offline tests. Each run publishes three new demo roles, submits five PDFs and five DOCX files, runs screening and changes three application statuses. The script uses up to six concurrent requests and saves a local JSON report of routes, timings and statuses. Allow a minute between runs for rate limits to reset.
