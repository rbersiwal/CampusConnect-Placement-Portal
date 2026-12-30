# CampusConnect architecture notes

CampusConnect models company recruitment as scheduled campus drives rather than open-ended job listings.

## Application structure

- `app/main.py`: FastAPI API, SQLAlchemy persistence, authentication, additive SQLite schema migration, drive schedule and application workflows.
- `app/static/`: single-page placement dashboard and student/admin interface.
- `placement.db`: local SQLite database, created/extended at startup.
- `uploads/`: local PDF resume storage; deployment can override it with `UPLOAD_DIR`.

## Data model

- `User`: account, role, department and graduation year.
- `Job`: one company role/drive, logo URL, location, package, eligibility, registration window, drive dates and interview date. The existing table is extended in place so existing accounts, drives and applications are preserved.
- `Application`: student-to-drive association, submitted resume name, selection status and timestamp. A unique constraint prevents duplicate applications.

## Persistence and deployment

SQLite and local filesystem uploads are the local defaults. Render mounts a persistent disk for both the database and uploaded resumes. The Docker image exposes a data volume for both. SQLite is suitable for a small single-instance starter; multi-instance institutional deployments should use managed PostgreSQL and private object storage.

The local demo administrator is seeded for convenience. Render injects administrator credentials and a signing key via environment variables. Student registration cannot assign the administrator role.
