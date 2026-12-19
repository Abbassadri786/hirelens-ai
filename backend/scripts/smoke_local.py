"""Exercise the local PostgreSQL API in a rolled-back transaction."""

import os
import secrets
from tempfile import TemporaryDirectory

os.environ.update(
    EMBEDDINGS_ENABLED="false",
    GEMINI_API_KEY="",
    GROQ_API_KEY="",
    OLLAMA_ENABLED="false",
    DEBUG="false",
)

from io import BytesIO

import jwt
from alembic.config import Config
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema
from starlette.routing import compile_path

from alembic import command
from app.core.config import settings
from app.db.session import engine, get_db
from app.main import app


def main():
    if settings.is_production or engine.url.host not in ("localhost", "127.0.0.1", "::1"):
        raise RuntimeError("Use a local development database")
    with TemporaryDirectory() as directory, engine.connect() as connection:
        settings.UPLOAD_STORAGE_PATH = directory
        transaction = connection.begin()

        def session():
            with Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
                expire_on_commit=False,
                autoflush=False,
            ) as db:
                yield db

        app.dependency_overrides[get_db] = session
        try:
            # Isolate the entire migration chain, including its version table.
            schema = "smoke_" + secrets.token_hex(8)
            connection.execute(CreateSchema(schema))
            connection.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            config = Config("alembic.ini")
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            with TestClient(app) as client:
                operations = {
                    (method, path): (compile_path(path)[0], spec["responses"])
                    for path, methods in app.openapi()["paths"].items()
                    for method, spec in methods.items()
                }
                covered = set()

                def request(method, path, expected=None, **kwargs):
                    token = client.cookies.get("hirelens_csrf")
                    response = client.request(
                        method,
                        "/api/v1/" + path,
                        headers={"X-CSRF-Token": token} if token else {},
                        **kwargs,
                    )
                    print(method, path, response.status_code, flush=True)
                    operation = next(
                        key
                        for key, (pattern, _) in operations.items()
                        if key[0] == method.lower() and pattern.fullmatch(response.request.url.path)
                    )
                    covered.add(operation)
                    if expected is None:
                        expected = next(
                            int(code) for code in operations[operation][1] if code.startswith("2")
                        )
                    if response.status_code != expected:
                        raise RuntimeError(
                            f"{method} {path} expected {expected}, got {response.status_code}"
                        )
                    if path in ("auth/login", "auth/refresh"):
                        token = client.cookies["hirelens_access"]
                        claims = jwt.decode(
                            token,
                            settings.JWT_SECRET_KEY.get_secret_value(),
                            algorithms=[settings.JWT_ALGORITHM],
                            audience="hirelens:access",
                        )
                        seconds = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
                        assert claims["exp"] - claims["iat"] == seconds
                        assert any(
                            "hirelens_access=" in cookie and f"Max-Age={seconds}" in cookie
                            for cookie in response.headers.get_list("set-cookie")
                        )
                        print("Access and cookie lifetime", seconds)
                    return response.json() if response.content else None

                credentials = dict(
                    email=secrets.token_hex(8) + "@example.com",
                    password=secrets.token_urlsafe(24) + "Aa1!",
                )
                request(
                    "POST",
                    "auth/register",
                    json=dict(
                        **credentials,
                        full_name="Demo Recruiter",
                        organization_name="Demo " + secrets.token_hex(5),
                    ),
                )
                request("POST", "auth/login", json=credentials)
                request("GET", "auth/csrf")
                for path in (
                    "health",
                    "ready",
                    "organizations/me",
                    "jobs",
                    "jobs/public",
                    "analytics/score-distribution",
                ):
                    request("GET", path)
                request("GET", "auth/me")
                client.cookies.delete("hirelens_access")
                request("POST", "auth/refresh")
                request("GET", "auth/me")
                job = request(
                    "POST",
                    "jobs",
                    json=dict(
                        title="Engineer",
                        description="Build Python services with PostgreSQL",
                        required_skills=["Python"],
                    ),
                )
                job_id = job["id"]
                request("PATCH", f"jobs/{job_id}", json=dict(status="PUBLISHED", is_public=True))
                request("GET", f"jobs/{job_id}")
                request("GET", f"jobs/public/{job_id}")
                for invalid_update in (
                    {"title": "  "},
                    {"description": None},
                    {"is_public": None},
                    {"status": None},
                ):
                    request("PATCH", f"jobs/{job_id}", expected=422, json=invalid_update)
                doc = Document()
                doc.add_paragraph(
                    "SQL Interview Questions: What is SQL? What is a key? What is a join?"
                )
                invalid = BytesIO()
                doc.save(invalid)
                rejected = client.post(
                    f"/api/v1/applications/public/{job_id}",
                    headers={
                        "X-CSRF-Token": client.cookies["hirelens_csrf"],
                        "Origin": settings.FRONTEND_ORIGIN,
                    },
                    data=dict(full_name="Demo Applicant", email="applicant@example.com"),
                    files={
                        "resume_file": (
                            "questions.docx",
                            invalid.getvalue(),
                            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        )
                    },
                )
                assert rejected.status_code == 422, rejected.status_code
                assert "question sheet" in rejected.json()["detail"]
                assert rejected.headers["access-control-allow-origin"] == settings.FRONTEND_ORIGIN

                doc = Document()
                doc.add_paragraph(
                    "Demo Applicant. Python developer with 5 years of professional experience building backend APIs."
                )
                buf = BytesIO()
                doc.save(buf)
                result = request(
                    "POST",
                    f"applications/public/{job_id}",
                    data=dict(full_name="Demo Applicant", email="applicant@example.com"),
                    files={
                        "resume_file": (
                            "test.docx",
                            buf.getvalue(),
                            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        )
                    },
                )
                app_id = result["id"]
                request("GET", f"applications/{app_id}")
                request("PATCH", f"applications/{app_id}/status", json={"status": "SHORTLISTED"})
                result = request("POST", f"screening/applications/{app_id}/run")
                assert (
                    request("POST", f"screening/applications/{app_id}/enqueue")["id"]
                    == result["id"]
                )
                assert request("POST", f"screening/jobs/{job_id}/enqueue")["queued"] == 1
                request("DELETE", f"jobs/{job_id}", expected=409)
                draft = request(
                    "POST",
                    "jobs",
                    json={
                        "title": "Temporary draft",
                        "description": "Temporary role without applications",
                    },
                )
                request("DELETE", "jobs/" + draft["id"], expected=204)
                for path in (
                    "jobs/public/analytics",
                    "applications",
                    "screening",
                    f"screening/applications/{app_id}",
                    "operations/screening-queue",
                    "analytics/overview",
                    "analytics/fairness",
                    "audit",
                ):
                    request("GET", path)
                request("POST", "auth/logout")
                request("GET", "auth/me", expected=401)
                assert not operations.keys() - covered, operations.keys() - covered
                print("Verified", len(operations), "API operations")
        finally:
            app.dependency_overrides.pop(get_db)
            transaction.rollback()


if __name__ == "__main__":
    main()
