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

## Project Architecture and Working

CampusConnect is a full-stack campus placement management portal designed to simplify the placement process for students and administrators.

1. Student Registration and Login

- Students can create an account and log in securely.
- User authentication is handled by the backend.
- Passwords are stored in hashed form.

2. Student Dashboard

- View available placement opportunities.
- Browse and search job listings.
- Check company and job information.
- Upload resumes in PDF format.
- Apply for placement opportunities.

3. Application Management

- Students can submit applications for available jobs.
- Application information is stored in the database.
- Students can track the status of their applications.

4. Admin Dashboard

- Administrators can add and manage job postings.
- View student applications.
- Update application statuses.
- Manage placement opportunities.

Technology Stack

Technology| Purpose
HTML| Webpage structure
CSS| Styling and responsive design
JavaScript| Frontend functionality
Python| Backend programming
FastAPI| Backend API development
SQLAlchemy| Database interaction
SQLite| Data storage
JWT| User authentication

System Architecture

The application follows a frontend-backend architecture.

1. The frontend provides the interface for students and administrators.
2. JavaScript sends HTTP requests to the FastAPI backend.
3. FastAPI processes requests, performs authentication and handles application logic.
4. SQLAlchemy communicates with the SQLite database.
5. The backend returns responses to the frontend, where the results are displayed to users.

Project Workflow

Student/Admin → Frontend Interface → FastAPI Backend → Database → Response to Frontend

Key Features

- Student authentication and registration.
- Job listing and search functionality.
- PDF resume uploads.
- Online job applications.
- Application status tracking.
- Admin job and application management.

Future Improvements

- Email notifications for application updates.
- Advanced placement analytics.
- Company-specific placement drive scheduling.
- Integration with a cloud database and file storage.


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
