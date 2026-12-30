from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import os
import uuid
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    inspect,
    text,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(ROOT / "uploads"))).expanduser()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'placement.db'}")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET = os.getenv("SECRET_KEY", "dev-only-change-this-secret")
ALGORITHM = "HS256"
MAX_RESUME_SIZE = 5 * 1024 * 1024


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="student", nullable=False)
    department = Column(String(100), default="")
    graduation_year = Column(Integer, default=2027)
    created_at = Column(DateTime, default=datetime.utcnow)


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    company = Column(String(120), nullable=False)
    title = Column(String(160), nullable=False)
    location = Column(String(120), default="India")
    job_type = Column(String(60), default="Full-time")
    package = Column(String(80), default="Not disclosed")
    description = Column(Text, default="")
    eligibility = Column(Text, default="")
    deadline = Column(String(30), default="")
    company_logo = Column(String(500), default="", nullable=False)
    registration_open_date = Column(String(10), default="", nullable=False)
    registration_close_date = Column(String(10), default="", nullable=False)
    opening_date = Column(String(10), default="", nullable=False)
    closing_date = Column(String(10), default="", nullable=False)
    interview_date = Column(String(10), default="", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    status = Column(String(30), default="Applied")
    resume_filename = Column(String(255), default="")
    applied_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="unique_student_job"),)


Base.metadata.create_all(bind=engine)


def migrate_job_columns():
    columns = {
        "company_logo": "VARCHAR(500) NOT NULL DEFAULT ''",
        "registration_open_date": "VARCHAR(10) NOT NULL DEFAULT ''",
        "registration_close_date": "VARCHAR(10) NOT NULL DEFAULT ''",
        "opening_date": "VARCHAR(10) NOT NULL DEFAULT ''",
        "closing_date": "VARCHAR(10) NOT NULL DEFAULT ''",
        "interview_date": "VARCHAR(10) NOT NULL DEFAULT ''",
    }
    existing = {column["name"] for column in inspect(engine).get_columns("jobs")}
    with engine.begin() as connection:
        for name, definition in columns.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE jobs ADD COLUMN {name} {definition}"))


migrate_job_columns()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def token_for(user):
    return jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(days=3)},
        SECRET,
        algorithm=ALGORITHM,
    )


bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
):
    if not creds:
        raise HTTPException(401, "Please sign in")
    try:
        payload = jwt.decode(creds.credentials, SECRET, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (JWTError, ValueError, KeyError):
        raise HTTPException(401, "Session expired. Please sign in again.")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(401, "Account not found")
    return user


def admin_only(user=Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Admin access required")
    return user


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    department: str = Field(default="", max_length=100)
    graduation_year: int = Field(default=2027, ge=1970, le=2100)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class DriveCreateIn(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=160)
    location: str = Field(default="India", max_length=120)
    job_type: str = Field(default="Full-time", max_length=60)
    package: str = Field(default="Not disclosed", max_length=80)
    description: str = ""
    eligibility: str = ""
    company_logo: str = Field(default="", max_length=500)
    registration_open_date: str = Field(default="", max_length=10)
    registration_close_date: str = Field(default="", max_length=10)
    opening_date: str = Field(default="", max_length=10)
    closing_date: str = Field(default="", max_length=10)
    interview_date: str = Field(default="", max_length=10)


app = FastAPI(title="CampusConnect Placement Portal", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=ROOT / "app" / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "app" / "static" / "index.html")


@app.post("/api/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "Email already registered")
    user = User(
        name=data.name.strip(),
        email=email,
        password_hash=pwd.hash(data.password),
        department=data.department.strip(),
        graduation_year=data.graduation_year,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": token_for(user), "user": public_user(user)}


@app.post("/api/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == str(data.email).lower()).first()
    if not user or not pwd.verify(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"token": token_for(user), "user": public_user(user)}


def public_user(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "department": user.department,
        "graduation_year": user.graduation_year,
    }


@app.get("/api/me")
def me(user=Depends(get_current_user)):
    return public_user(user)


@app.get("/api/drives")
@app.get("/api/jobs")
def list_jobs(q: str = "", db: Session = Depends(get_db)):
    query = db.query(Job)
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Job.title.ilike(like))
            | (Job.company.ilike(like))
            | (Job.location.ilike(like))
        )
    return [job_json(job) for job in query.order_by(Job.created_at.desc()).all()]


def drive_status(job):
    today = date.today()
    opening = date.fromisoformat(job.opening_date) if job.opening_date else None
    closing = date.fromisoformat(job.closing_date) if job.closing_date else None
    if closing and today > closing:
        return "Completed"
    if opening and today < opening:
        return "Upcoming"
    if opening or closing:
        return "Ongoing"
    return "Upcoming"


def job_json(job):
    return {
        "id": job.id,
        "company": job.company,
        "company_logo": job.company_logo,
        "title": job.title,
        "location": job.location,
        "job_type": job.job_type,
        "package": job.package,
        "description": job.description,
        "eligibility": job.eligibility,
        "deadline": job.deadline,
        "registration_open_date": job.registration_open_date,
        "registration_close_date": job.registration_close_date,
        "opening_date": job.opening_date,
        "closing_date": job.closing_date,
        "interview_date": job.interview_date,
        "drive_status": drive_status(job),
    }


def validate_drive_data(data: DriveCreateIn):
    parsed_dates = {}
    for field in (
        "registration_open_date",
        "registration_close_date",
        "opening_date",
        "closing_date",
        "interview_date",
    ):
        value = getattr(data, field).strip()
        if value:
            try:
                date.fromisoformat(value)
            except ValueError:
                raise HTTPException(400, f"{field.replace('_', ' ').capitalize()} must be a valid date")
        parsed_dates[field] = value

    for start, end, label in (
        ("registration_open_date", "registration_close_date", "Registration"),
        ("opening_date", "closing_date", "Drive"),
    ):
        if parsed_dates[start] and parsed_dates[end] and parsed_dates[start] > parsed_dates[end]:
            raise HTTPException(400, f"{label} opening date must be on or before its closing date")

    if data.company_logo:
        logo_url = urlsplit(data.company_logo)
        if logo_url.scheme not in ("http", "https") or not logo_url.netloc:
            raise HTTPException(400, "Company logo must be an http or https URL")
    return parsed_dates


@app.post("/api/drives")
@app.post("/api/jobs")
def create_job(
    data: DriveCreateIn,
    db: Session = Depends(get_db),
    admin=Depends(admin_only),
):
    dates = validate_drive_data(data)
    job = Job(
        company=data.company.strip(),
        title=data.title.strip(),
        location=data.location.strip(),
        job_type=data.job_type.strip(),
        package=data.package.strip(),
        description=data.description.strip(),
        eligibility=data.eligibility.strip(),
        company_logo=data.company_logo.strip(),
        **dates,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job_json(job)


@app.delete("/api/drives/{job_id}")
@app.delete("/api/jobs/{job_id}")
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    admin=Depends(admin_only),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Drive not found")
    db.query(Application).filter(Application.job_id == job_id).delete()
    db.delete(job)
    db.commit()
    return {"ok": True}


@app.post("/api/drives/{job_id}/apply")
@app.post("/api/jobs/{job_id}/apply")
async def apply(
    job_id: int,
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    if user.role != "student":
        raise HTTPException(403, "Only student accounts can apply")
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Drive not found")
    if db.query(Application).filter_by(user_id=user.id, job_id=job_id).first():
        raise HTTPException(409, "You have already applied")
    today = date.today().isoformat()
    if job.registration_open_date and today < job.registration_open_date:
        raise HTTPException(400, "Registration has not opened for this drive")
    if job.registration_close_date and today > job.registration_close_date:
        raise HTTPException(400, "Registration has closed for this drive")
    if (resume.filename or "").lower().endswith(".pdf") is False:
        raise HTTPException(400, "Please upload your resume as a PDF")
    if resume.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(400, "Only PDF resumes are accepted")
    content = await resume.read(MAX_RESUME_SIZE + 1)
    if len(content) > MAX_RESUME_SIZE:
        raise HTTPException(400, "Resume must be 5 MB or smaller")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "The uploaded file is not a valid PDF")

    filename = f"{uuid.uuid4().hex}.pdf"
    resume_path = UPLOAD_DIR / filename
    resume_path.write_bytes(content)
    application = Application(user_id=user.id, job_id=job_id, resume_filename=filename)
    db.add(application)
    try:
        db.commit()
        db.refresh(application)
    except SQLAlchemyError:
        db.rollback()
        resume_path.unlink(missing_ok=True)
        raise
    return {"message": "Application submitted", "application_id": application.id}


@app.get("/api/applications")
def my_applications(db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = (
        db.query(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .filter(Application.user_id == user.id)
        .order_by(Application.applied_at.desc())
        .all()
    )
    return [
        {
            "id": application.id,
            "status": application.status,
            "applied_at": application.applied_at.isoformat(),
            "job": job_json(job),
        }
        for application, job in rows
    ]


@app.get("/api/applications/{application_id}/resume")
def download_resume(
    application_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    application = db.get(Application, application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    if user.role != "admin" and application.user_id != user.id:
        raise HTTPException(403, "You cannot access this resume")
    resume_path = UPLOAD_DIR / application.resume_filename
    if not application.resume_filename or not resume_path.is_file():
        raise HTTPException(404, "Resume file not found")
    return FileResponse(resume_path, media_type="application/pdf", filename="resume.pdf")


@app.get("/api/admin/applications")
def all_applications(db: Session = Depends(get_db), admin=Depends(admin_only)):
    rows = (
        db.query(Application, Job, User)
        .join(Job, Application.job_id == Job.id)
        .join(User, Application.user_id == User.id)
        .order_by(Application.applied_at.desc())
        .all()
    )
    return [
        {
            "id": application.id,
            "status": application.status,
            "applied_at": application.applied_at.isoformat(),
            "resume_filename": application.resume_filename,
            "student": public_user(student),
            "job": job_json(job),
        }
        for application, job, student in rows
    ]


@app.patch("/api/admin/applications/{application_id}")
def update_application(
    application_id: int,
    data: dict,
    db: Session = Depends(get_db),
    admin=Depends(admin_only),
):
    application = db.get(Application, application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    status = data.get("status")
    if status not in ("Applied", "Shortlisted", "Interview", "Selected", "Rejected"):
        raise HTTPException(400, "Invalid status")
    application.status = status
    db.commit()
    return {"ok": True}


@app.get("/api/admin/stats")
def stats(db: Session = Depends(get_db), admin=Depends(admin_only)):
    today = date.today().isoformat()
    upcoming = (
        db.query(Job)
        .filter(
            (Job.opening_date == "")
            | (Job.opening_date > today)
        )
        .count()
    )
    return {
        "companies": db.query(func.count(func.distinct(Job.company))).scalar() or 0,
        "upcoming_drives": upcoming,
        "students": db.query(User).filter_by(role="student").count(),
        "applications": db.query(Application).count(),
        "jobs": db.query(Job).count(),
        "shortlisted": db.query(Application)
        .filter(Application.status.in_(["Shortlisted", "Interview", "Selected"]))
        .count(),
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


def seed():
    db = SessionLocal()
    try:
        admin_email = os.getenv("ADMIN_EMAIL", "admin@campusconnect.demo").lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "Admin@12345")
        admin = db.query(User).filter_by(email=admin_email).first()
        if not admin:
            db.add(
                User(
                    name="Placement Admin",
                    email=admin_email,
                    password_hash=pwd.hash(admin_password),
                    role="admin",
                )
            )
        elif os.getenv("ADMIN_PASSWORD"):
            admin.password_hash = pwd.hash(admin_password)

        if db.query(Job).count() == 0:
            today = date.today()
            db.add_all(
                [
                    Job(
                        company="NovaTech",
                        title="Graduate Software Engineer",
                        location="Bengaluru / Hybrid",
                        package="₹8–12 LPA",
                        job_type="Full-time",
                        registration_open_date=today.isoformat(),
                        registration_close_date=(today + timedelta(days=7)).isoformat(),
                        opening_date=(today + timedelta(days=10)).isoformat(),
                        closing_date=(today + timedelta(days=14)).isoformat(),
                        interview_date=(today + timedelta(days=18)).isoformat(),
                        description="Build reliable web services and user-facing products with a collaborative engineering team.",
                        eligibility="B.Tech / B.E. in a relevant discipline; programming fundamentals and problem-solving skills.",
                    ),
                    Job(
                        company="DataNest",
                        title="Associate Data Analyst",
                        location="Gurugram",
                        package="₹5–7 LPA",
                        job_type="Full-time",
                        registration_open_date=(today + timedelta(days=2)).isoformat(),
                        registration_close_date=(today + timedelta(days=10)).isoformat(),
                        opening_date=(today + timedelta(days=15)).isoformat(),
                        closing_date=(today + timedelta(days=18)).isoformat(),
                        interview_date=(today + timedelta(days=20)).isoformat(),
                        description="Turn business data into clear insights using SQL, Python and dashboards.",
                        eligibility="Comfortable with SQL, spreadsheets and basic statistics.",
                    ),
                    Job(
                        company="CloudSprint",
                        title="DevOps Engineer Intern",
                        location="Remote",
                        package="₹20,000/month",
                        job_type="Internship",
                        registration_open_date=(today - timedelta(days=3)).isoformat(),
                        registration_close_date=(today + timedelta(days=2)).isoformat(),
                        opening_date=(today - timedelta(days=2)).isoformat(),
                        closing_date=(today + timedelta(days=5)).isoformat(),
                        interview_date=(today + timedelta(days=7)).isoformat(),
                        description="Support CI/CD workflows, cloud deployments, monitoring and automation.",
                        eligibility="Basic Linux, Git and scripting knowledge.",
                    ),
                ]
            )
        db.commit()
    finally:
        db.close()


seed()
