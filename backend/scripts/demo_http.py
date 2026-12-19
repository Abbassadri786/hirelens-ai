"""Create local demo jobs and exercise the HTTP recruitment workflow."""

import argparse
import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
from io import BytesIO
from itertools import count
from pathlib import Path

import httpx
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

ROLES = [
    ("Backend Engineer", ["Python", "FastAPI", "PostgreSQL"], "Docker", "Pune"),
    ("Frontend Engineer", ["React", "TypeScript", "CSS"], "Next.js", "Bengaluru"),
    ("Data Analyst", ["SQL", "Excel", "Power BI"], "Python", "Remote"),
]
PROFILES = [
    (
        "Avery Stone",
        6,
        "Python FastAPI PostgreSQL Docker",
        "Built a payments API with audit logging",
    ),
    (
        "Rowan Chen",
        5,
        "React TypeScript CSS Next.js",
        "Shipped accessible dashboards and component tests",
    ),
    ("Morgan Reed", 4, "SQL Excel Power BI Python", "Automated weekly inventory reporting"),
    ("Sam Taylor", 1, "Python Flask SQLite", "Built a volunteer scheduling service"),
    ("Jamie Park", 2, "React CSS JavaScript", "Developed mobile-friendly store pages"),
    ("Casey Brooks", 3, "SQL Excel Tableau", "Tracked sales trends across five regions"),
    ("Alex Gray", 0, "Figma Sketch", "Prototyped a booking flow for a student project"),
    ("Drew Shah", 7, "React TypeScript CSS Next.js", "Maintained a shared design system"),
    ("Charlie Blake", 1, "Java Kotlin", "Created an Android study planner"),
    (
        "Jordan Lake",
        8,
        "Python FastAPI Postgres Docker",
        "Migrated a billing platform to container services",
    ),
]


def document(lines, pdf):
    buf = BytesIO()
    if pdf:
        writer = PdfWriter()
        page = writer.add_blank_page(612, 792)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F1"): font})
        stream = DecodedStreamObject()
        stream.set_data(
            (
                "BT /F1 11 Tf 44 744 Td 22 TL "
                + " ".join(f"({line}) Tj T*" for line in lines)
                + " ET"
            ).encode("ascii")
        )
        page.replace_contents(stream)
        writer.write(buf)
        return ("resume.pdf", buf.getvalue(), "application/pdf")
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    doc.save(buf)
    return (
        "resume.docx",
        buf.getvalue(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("admin_id")
    args = parser.parse_args()
    token = getpass("Local access token: ").strip()
    run = secrets.token_hex(3)
    report = Path("demo-" + run + ".json")
    rows = []
    sequence = count()
    with httpx.Client(
        base_url="http://127.0.0.1:8000/api/v1/",
        timeout=45,
        trust_env=False,
        cookies={"hirelens_access": token},
    ) as client:

        def check(method, path, expected=200, **kwargs):
            n = next(sequence)
            response = client.request(method, path, **kwargs)
            data = response.json()
            ok = response.status_code in (expected if isinstance(expected, tuple) else (expected,))
            if response.status_code >= 400:
                ok = ok and bool(data.get("detail"))
            rows.append(
                dict(
                    index=n,
                    method=method,
                    path=path,
                    status=response.status_code,
                    expected=expected,
                    passed=ok,
                    ms=round(response.elapsed.total_seconds() * 1000),
                )
            )
            print(n, method, path, response.status_code, flush=True)
            if not ok:
                raise RuntimeError(f"Unexpected {response.status_code} at {path}")
            return data

        try:
            me = check("GET", "auth/me")
            if me["id"] != args.admin_id or me["role"] != "ORGANIZATION_ADMIN":
                raise RuntimeError("Wrong admin")
            check("GET", "auth/csrf")
            client.headers["X-CSRF-Token"] = client.cookies["hirelens_csrf"]
            jobs = []
            for title, skills, preferred, city in ROLES:
                payload = dict(
                    title=f"{title} [Demo {run}]",
                    description=f"Join the {title} team to build reliable products using "
                    + ", ".join(skills)
                    + ". Collaborate on design, testing and delivery.",
                    location=city,
                    employment_type="Full-time",
                    min_experience_years=3,
                    required_skills=skills,
                    preferred_skills=[preferred],
                )
                job = check("POST", "jobs", 201, json=payload)
                jid = job["id"]
                jobs.append(jid)
                check("GET", f"jobs/public/{jid}", 404)
                check("PATCH", "jobs/" + jid, json=dict(status="PUBLISHED", is_public=True))
                assert check("GET", "jobs/public/" + jid)["title"] == payload["title"]
            docs = [
                document(
                    [
                        name,
                        "Experience",
                        f"{years} years of professional experience",
                        work,
                        "Skills",
                        skills,
                        "Education",
                        "Bachelor of Science",
                        "Projects",
                        work,
                    ],
                    i % 2 == 0,
                )
                for i, (name, years, skills, work) in enumerate(PROFILES)
            ]

            def apply(i):
                return check(
                    "POST",
                    "applications/public/" + jobs[i % 3],
                    (201, 409),
                    data=dict(full_name=PROFILES[i][0], email=f"demo-{run}-{i}@example.com"),
                    files={"resume_file": docs[i]},
                )

            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(apply, [0, 0, 0, *range(1, 10)]))
                ids = [r["id"] for r in results if "id" in r]
                assert len(set(ids)) == len(ids) == 10

                def screen(a):
                    return check("POST", f"screening/applications/{a}/run")

                scores = list(pool.map(screen, [ids[0], *ids]))
                assert scores[0]["id"] == scores[1]["id"]
                for aid, score in zip(ids, scores[1:], strict=True):
                    assert 0 <= score["overall_score"] <= 100 and score["explanation"]
                    assert check("GET", "screening/applications/" + aid)["id"] == score["id"]
                    assert check("GET", "applications/" + aid)["id"] == aid
                for aid, status in zip(
                    ids[:3], ["UNDER_REVIEW", "SHORTLISTED", "REJECTED"], strict=True
                ):
                    assert (
                        check("PATCH", f"applications/{aid}/status", json={"status": status})[
                            "status"
                        ]
                        == status
                    )
                check("PATCH", f"applications/{ids[0]}/status", 422, json={"status": "INVALID"})
                check("POST", "jobs", 422, json={"title": ""})
                paths = [
                    "health",
                    "ready",
                    "organizations/me",
                    "jobs",
                    "jobs/public",
                    "jobs/public/analytics",
                    "applications",
                    "screening",
                    "analytics/overview",
                    "analytics/score-distribution",
                    "analytics/fairness",
                    "audit",
                    "operations/screening-queue",
                ]
                data = dict(
                    zip(paths, pool.map(lambda path: check("GET", path), paths), strict=True)
                )
                assert set(ids) <= {a["id"] for a in data["applications"]}
                for filename, body, expected in [
                    ("empty.pdf", b"", 400),
                    ("fake.pdf", b"plain text", 400),
                    ("broken.pdf", b"%PDF-broken", 422),
                ]:
                    check(
                        "POST",
                        "applications/public/" + jobs[0],
                        expected,
                        data=dict(full_name="Invalid Example", email=f"invalid-{run}@example.com"),
                        files={"resume_file": (filename, body, "application/pdf")},
                    )
            print("PASS", len(rows), run)
        finally:
            report.write_text(json.dumps(sorted(rows, key=lambda r: r["index"]), indent=2))


if __name__ == "__main__":
    main()
