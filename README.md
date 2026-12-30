# CampusConnect — Campus Placement Portal

A working campus placement starter built with FastAPI, SQLAlchemy, SQLite and a responsive HTML/CSS/JavaScript frontend. Students create an account before accessing their placement dashboard. Placement administrators publish company drives and manage student applications.

## Placement workflows

### Students
- Create an account with department and graduation year, then sign in to the portal.
- Browse upcoming, ongoing and completed campus drives.
- Review company, logo, role, package, location, eligibility and the complete schedule.
- Apply with a PDF resume (up to 5 MB) during the drive's registration window.
- Track applications, shortlist/interview status and selection outcomes.

### Placement administrators
- Review counts for companies, upcoming drives, registered students and applications.
- Add a company and schedule a drive with registration, drive and interview dates.
- Review applicants, download submitted resumes and update selection status.
- Remove drives that are no longer active.

### Data and access
- SQLite stores accounts, drives and applications. Existing `jobs` data is extended in place when the app starts.
- Resume files use randomized names and are stored locally in `uploads/` by default.
- Student and administrator endpoints require a signed-in account; only administrators can schedule drives or change application status.
- Resume downloads are limited to the owner and placement administrators.
- Legacy `/api/jobs` routes remain available alongside the placement-specific `/api/drives` routes.

## Run locally

Requires Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Interactive API documentation is at <http://127.0.0.1:8000/docs>.

By default, SQLite data persists in `placement.db` and resumes persist in `uploads/`. The app creates the database tables and the local upload directory on startup. To customize these locations, set `DATABASE_URL` and `UPLOAD_DIR`; see `.env.example`.

### Local demo administrator

- Email: `admin@campusconnect.demo`
- Password: `Admin@12345`

These are local starter credentials only. Change them before sharing a local instance. Public student registration cannot create administrator accounts.

## Deploy on Render

The included `render.yaml` configures a persistent 1 GB disk mounted at `/var/data`. SQLite data is stored at `/var/data/placement.db` and uploaded resumes at `/var/data/uploads`, so both survive service restarts and redeployments. The blueprint uses a paid Starter web service because persistent disks require a paid Render service.

1. Push the project to a Git repository and create a Render Blueprint from `render.yaml`.
2. In the Render service environment settings, retrieve/set `ADMIN_EMAIL` and the generated `ADMIN_PASSWORD`. Set a strong `SECRET_KEY` if rotating the generated one.
3. Deploy and sign into the administrator account to schedule the first drives.

Keep the disk attached to the service and back up its data. A single SQLite disk is appropriate for a small starter deployment; move to managed PostgreSQL and private object storage before scaling to multiple instances or handling institutional production data.

## Docker

```powershell
docker build -t campusconnect .
docker run --rm -p 8000:8000 -v campusconnect-data:/var/lib/campusconnect campusconnect
```

The named volume persists the SQLite database and `uploads/`. Set `SECRET_KEY`, `ADMIN_EMAIL` and `ADMIN_PASSWORD` as container environment variables before exposing the service.

## API overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/api/register` | Public | Create a student account |
| POST | `/api/login` | Public | Sign in |
| GET | `/api/me` | Signed in | Get the current account |
| GET | `/api/drives` | Public | List/search campus drives |
| POST | `/api/drives` | Admin | Add a company and schedule a drive |
| DELETE | `/api/drives/{id}` | Admin | Remove a drive |
| POST | `/api/drives/{id}/apply` | Student | Apply with a PDF resume |
| GET | `/api/applications` | Student | View own applications |
| GET | `/api/applications/{id}/resume` | Owner or admin | Download a submitted resume |
| GET | `/api/admin/stats` | Admin | Placement dashboard metrics |
| GET | `/api/admin/applications` | Admin | Review all applications |
| PATCH | `/api/admin/applications/{id}` | Admin | Update application/selection status |
| GET | `/api/health` | Public | Health check |

## Before institutional use

This starter provides local SQLite and filesystem resume persistence. It is not a complete production placement system: configure and protect deployment credentials, use managed database/object storage for larger deployments, and add institutional account verification, audit logging, backup/retention policies, rate limiting and resume malware scanning before handling real student records.
