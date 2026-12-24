# Smart Campus Placement System

A full-stack web platform that streamlines campus recruitment using **Django REST Framework**, **React.js**, and **TF-IDF + cosine-similarity recommendations**.

## Live Demo

- **Frontend:** [Open the Campus Placement System](https://campus-placement-system-yt2o.onrender.com)
- **Backend health:** [Check API status](https://campus-placement-system-backend-z7rp.onrender.com/health/)
- **Backend API base:** `https://campus-placement-system-backend-z7rp.onrender.com/api/`

The public demo uses shared synthetic accounts. See [Public demo logins](#public-demo-logins) before signing in. Do not enter real personal information.

---

## Table of Contents

- [Features](#features)
- [System Architecture](#system-architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Data Flow / Workflow](#data-flow--workflow)
- [Database Schema](#database-schema)
- [API Endpoints](#api-endpoints)
- [Getting Started](#getting-started)
- [Free Public Demo Deployment](#free-public-demo-deployment)
- [Running the Project](#running-the-project)
- [Default Credentials](#default-credentials)

---

## Features

| Role | Capabilities |
|---|---|
| **Student** | Register, maintain a profile, upload a private resume (PDF text and skills extracted automatically), search active jobs, view recommendations, apply, track status history, interviews, and notifications |
| **Recruiter** | Manage company listings, review and search applicants, view AI-recommended candidates, update application status, schedule interviews, and notify candidates |
| **Admin** | View placement pipeline analytics, search and suspend/restore user accounts, pause/restore job listings, record and update placement outcomes, and export a CSV report |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                          │
│              React.js + Bootstrap (Vite Dev Server)             │
│     Student Dashboard │ Recruiter Dashboard │ Admin Dashboard   │
└──────────────────────────────┬──────────────────────────────────┘
                               │  HTTP / REST (JSON)
                               │  JWT Authentication
┌──────────────────────────────▼──────────────────────────────────┐
│                     APPLICATION LAYER                           │
│                  Django + Django REST Framework                  │
│                                                                 │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐  │
│  │  Auth APIs   │  │  CRUD APIs   │  │  ML Engine APIs        │  │
│  │  (JWT)       │  │  (Student,   │  │  (Resume Parser,       │  │
│  │              │  │   Recruiter, │  │   Recommendation       │  │
│  │              │  │   Admin)     │  │   Engine)               │  │
│  └─────────────┘  └──────────────┘  └────────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
┌─────────────────┐   ┌────────────────────┐   ┌─────────────────┐
│ SQLite locally  │   │ Private S3 resume  │   │ Scikit-Learn +  │
│ PostgreSQL live │   │ storage + PyMuPDF  │   │ TF-IDF / cosine │
│                 │   │ text extraction    │   │ recommendations│
└─────────────────┘   └────────────────────┘   └─────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React.js 19, Vite, React Bootstrap, Axios, React Router v7 |
| Backend | Python 3.11, Django 5.2, Django REST Framework, SimpleJWT |
| Database | SQLite (local development), Supabase PostgreSQL (public demo) |
| Resume storage | Private Supabase S3-compatible bucket |
| ML | PyMuPDF (fitz), Scikit-Learn (TF-IDF, Cosine Similarity) |

---

## Project Structure

```
Campus Placement System/
├── backend/                     # Django Backend
│   ├── core/                    # Main app (models, views, serializers, urls)
│   │   ├── models.py            # User, StudentProfile, Company, Job, Application, Placement
│   │   ├── serializers.py       # DRF serializers for all models
│   │   ├── views.py             # API views for all roles
│   │   ├── urls.py              # API route definitions
│   │   └── admin.py             # Django admin registrations
│   ├── ml_engine/               # Machine Learning module
│   │   ├── resume_parser.py     # PDF text extraction and skill matching
│   │   └── recommender.py       # TF-IDF + Cosine Similarity job/student matching
│   ├── smart_placement/         # Django project settings
│   │   ├── settings.py
│   │   └── urls.py
│   ├── manage.py
│   └── requirements.txt
│
├── frontend/                    # React Frontend (Vite)
│   ├── src/
│   │   ├── api.js               # Axios instance with JWT interceptor
│   │   ├── context/
│   │   │   └── AuthContext.jsx   # Global authentication state
│   │   ├── components/
│   │   │   └── Navbar.jsx        # Role-aware navigation bar
│   │   ├── pages/
│   │   │   ├── Home.jsx
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx      # Multi-role registration (Student/Recruiter)
│   │   │   ├── student/
│   │   │   │   ├── StudentDashboard.jsx
│   │   │   │   └── AvailableJobs.jsx
│   │   │   ├── recruiter/
│   │   │   │   ├── RecruiterDashboard.jsx
│   │   │   │   ├── PostJob.jsx
│   │   │   │   └── JobApplications.jsx
│   │   │   └── admin/
│   │   │       └── AdminDashboard.jsx
│   │   ├── App.jsx
│   │   └── main.jsx
│   └── package.json
├── .github/workflows/           # Daily public-demo reset
├── render.yaml                  # Render API service
└── README.md
```

---

## Data Flow / Workflow

```mermaid
sequenceDiagram
    participant S as Student
    participant FE as React Frontend
    participant BE as Django Backend
    participant ML as ML Engine
    participant DB as SQLite or Supabase PostgreSQL

    S->>FE: Register & Upload Resume (PDF)
    FE->>BE: POST /api/auth/register/student/
    BE->>DB: Create User + StudentProfile
    FE->>BE: PATCH /api/student/profile/ (resume file)
    BE->>ML: parse_resume(storage_stream)
    ML-->>BE: Extracted skills list
    BE->>DB: Update StudentProfile.skills

    Note over BE,ML: When a Recruiter posts a job...
    BE->>DB: Store Job with required_skills

    S->>FE: View Recommended Jobs
    FE->>BE: GET /api/student/jobs/recommended/
    BE->>ML: get_job_recommendations_for_student(id)
    ML->>DB: Fetch student skills + all job requirements
    ML-->>BE: Ranked job list (Cosine Similarity)
    BE-->>FE: JSON response with matched jobs
```

---

## Database Schema

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│      User        │     │  StudentProfile   │     │     Company      │
├──────────────────┤     ├──────────────────┤     ├──────────────────┤
│ id               │◄──┐ │ id               │     │ id               │
│ username         │   └─│ user (FK)        │  ┌──│ user (FK)        │
│ email            │     │ first_name       │  │  │ name             │
│ password         │     │ last_name        │  │  │ description      │
│ role             │◄──┐ │ degree           │  │  │ website          │
└──────────────────┘   │ │ major            │  │  │ location         │
                       │ │ gpa              │  │  └──────────────────┘
                       │ │ resume (file)    │  │          │
                       │ │ skills (text)    │  │          │
                       │ └──────────────────┘  │  ┌──────▼───────────┐
                       │         │             │  │      Job         │
                       │         │             │  ├──────────────────┤
                       │  ┌──────▼───────────┐ │  │ id               │
                       │  │  Application     │ └──│ company (FK)     │
                       │  ├──────────────────┤    │ title            │
                       │  │ id               │    │ description      │
                       │  │ student (FK)     │    │ required_skills  │
                       │  │ job (FK) ────────┼───►│ salary_package   │
                       │  │ status           │    │ location         │
                       │  │ applied_on       │    │ is_active        │
                       │  │ cover_letter     │    └──────────────────┘
                       │  └──────────────────┘
                       │
                       │  ┌──────────────────┐
                       │  │   Placement      │
                       │  ├──────────────────┤
                       └──│ student (FK)     │
                          │ job (FK)         │
                          │ package_offered  │
                          │ placed_on        │
                          └──────────────────┘
```

---

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/student/` | Register a new student |
| POST | `/api/auth/register/recruiter/` | Register a new recruiter |
| POST | `/api/auth/login/` | Get JWT access + refresh tokens |
| POST | `/api/auth/refresh/` | Refresh JWT token |
| GET | `/api/auth/profile/` | Get current user info |

### Student
| Method | Endpoint | Description |
|---|---|---|
| GET/PATCH | `/api/student/profile/` | View/update profile & upload resume |
| GET | `/api/student/jobs/` | List all active jobs |
| GET | `/api/student/jobs/recommended/` | AI-recommended jobs for student |
| POST | `/api/student/jobs/apply/` | Apply to a job |
| GET | `/api/student/applications/` | View submitted applications |
| GET | `/api/applications/<id>/history/` | View status history for an owned application |
| GET | `/api/applications/<id>/interviews/` | View interviews for an owned application |
| GET | `/api/notifications/` | List the signed-in user's notifications |
| PATCH | `/api/notifications/<id>/read/` | Mark an owned notification as read |

### Recruiter
| Method | Endpoint | Description |
|---|---|---|
| GET/PATCH | `/api/recruiter/profile/` | View/update company profile |
| GET/POST | `/api/recruiter/jobs/` | List own jobs / post new job |
| GET/PUT/DELETE | `/api/recruiter/jobs/<id>/` | Manage a specific job |
| GET | `/api/recruiter/jobs/<id>/recommendations/` | AI-recommended students for a job |
| GET | `/api/recruiter/jobs/<id>/applications/` | View applications for a job |
| PATCH | `/api/recruiter/applications/<id>/status/` | Update application status |
| POST | `/api/applications/<id>/interviews/` | Schedule an interview for an owned active application |
| PATCH | `/api/recruiter/interviews/<id>/status/` | Update interview status |

### Admin
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/admin/dashboard/` | Placement analytics and application status summary |
| GET | `/api/admin/users/` | Search and page through user accounts |
| PATCH | `/api/admin/users/<id>/status/` | Suspend or restore an account (superuser protection applies) |
| GET | `/api/admin/jobs/` | Search and page through job listings |
| PATCH | `/api/admin/jobs/<id>/status/` | Pause or restore a listing without removing its applications |
| GET | `/api/admin/placements/` | List and search recorded placement outcomes |
| GET | `/api/admin/placements/eligible/` | List selected applicants who do not yet have a placement |
| POST | `/api/admin/placements/` | Record a placement for a selected applicant |
| PATCH | `/api/admin/placements/<id>/` | Update placement details |
| GET | `/api/admin/placements/export/` | Download a spreadsheet-safe placement CSV |

List APIs use page-number pagination and return `count`, `next`, `previous`, and `results`. Use the `search` query parameter on jobs, applications, users, and placements where available.

---

## Getting Started

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** and npm
- Git

### 1. Clone the Repository
```bash
git clone <repository-url>
cd "Campus Placement System"
```

### 2. Backend Setup
```bash
cd backend

# Create and activate virtual environment
python -m venv venv

# Windows
.\venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python manage.py makemigrations core
python manage.py migrate

# (Optional) Create a superuser for Django Admin access
python manage.py createsuperuser

# Create or refresh the local demo accounts and sample placement data
python manage.py seed_demo_data
```

### Demo accounts

The demo-data command is safe to run more than once. It creates or refreshes 10 student accounts, 5 recruiter accounts, 20 jobs, sample applications across the status workflow, interview examples, and placement outcomes. Existing non-demo records are not deleted. Re-running it does not reset or modify the administrator account.

| Role | Username | Password |
|---|---|---|
| Student | `student.demo` through `student.demo10` | `StudentDemo!2026` |
| Recruiter | `recruiter.demo` through `recruiter.demo5` | `RecruiterDemo!2026` |

Create a local administrator with `python manage.py createsuperuser`. Never copy local account data or passwords into a public demo.

### Local configuration

The backend defaults are intended for local development. Before deployment, set `DJANGO_DEBUG=false`, provide a private `DJANGO_SECRET_KEY`, configure `DJANGO_ALLOWED_HOSTS`, and set `CORS_ALLOWED_ORIGINS` to the frontend origins you trust. Uploaded resumes are served through an authenticated endpoint rather than public media URLs.

The frontend reads `VITE_API_URL` when Vite builds the app. Copy `frontend/.env.example` to `frontend/.env.local` for local work and set it to the API base URL, such as `http://localhost:8000/api/`. `.env.local` is ignored by Git. Variables prefixed with `VITE_` are embedded in browser code and are public; never put passwords, database URLs, or private API keys in them.

### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install
```

## Free Public Demo Deployment

The public deployment is a separate, synthetic-data-only sandbox. Do **not** upload `backend/db.sqlite3`, local `backend/media/`, a real database backup, or real student/resume data. The root `.gitignore` excludes local databases, uploads, virtual environments, and secrets. Create a fresh, empty Supabase project for this demo.

### 1. Prepare a clean public source repository

This project’s existing Git history contains a local SQLite database and tracked resume PDFs. They are excluded from the public snapshot and the current index, but old commits still contain them. **Do not make this existing repository public or push its history to a public repository.** If that history was ever public, treat the database and resumes as exposed; rotate any credentials and notify affected people as appropriate.

To publish the source safely, create a **new, empty GitHub repository** and copy the reviewed working tree into a new folder without its `.git` directory or local data. In PowerShell, from the project’s parent folder:

```powershell
$source = ".\Campus-Placement-System"
$destination = ".\Campus-Placement-System-public"
if (Test-Path $destination) {
    throw "Destination already exists; choose a new empty folder rather than overwriting it."
}
robocopy $source $destination /E /XD .git venv .venv node_modules media uploads resumes staticfiles dist build __pycache__ /XF *.sqlite3 *.sqlite3-* *.db *.pem *.key *.p12 *.pfx .env .env.* id_rsa id_rsa.* test_req.py
if ($LASTEXITCODE -ge 8) {
    throw "Copy failed. Inspect the Robocopy output before continuing."
}
Set-Location $destination
git init
git add .
git status --short
```

Before committing, inspect the copied files and confirm no private database, resume/upload folder, `.env`, private key, scratch request script, or real user data is staged. The source copy should contain the seed command, which generates synthetic students, recruiters, jobs, applications, interviews, and placement outcomes; it should **not** contain the local SQLite database or resume PDFs. For example:

```powershell
git ls-files | Select-String -Pattern '(^|/)(\.env|.*\.(sqlite3?|db|pdf|pem|key|p12|pfx)$|media/|uploads?/|resumes/|id_rsa)|(^|/)test_req\.py$'
```

If that prints any path, stop and remove the sensitive file from the **new snapshot** before committing. Then review the staged diff and make the initial commit in the new folder:

```powershell
git diff --cached --check
git diff --cached
git commit -m "Initial public source release"
git branch -M main
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-NEW-REPOSITORY.git
git push -u origin main
```

Do not use the existing repository as the origin for this clean-history release. The public website uses its separate, empty PostgreSQL database and the explicit public-demo seed mode; never import local records.

Keep all provider credentials in provider secret settings; never put them in `.env` files committed to GitHub or paste them into chat. The daily reset workflow is in `.github/workflows/reset-public-demo.yml`.

### 2. Configure the Supabase database

1. Create a fresh Supabase project for the public demo.
2. In Supabase **Connect**, copy the PostgreSQL **session pooler** connection string (recommended for hosts that need IPv4). Use it as `DATABASE_URL`; replace the password placeholder and URL-encode special characters in the password if needed.
3. Do not import the local SQLite database. Render runs migrations and seeds only the synthetic public demo accounts and records; startup stops if the configured PostgreSQL database already has any non-demo user accounts.

The public demo disables account registration and resume uploads, so it uses local ephemeral media storage and does not need a Supabase Storage bucket or S3 credentials. For a non-demo production deployment, configure a private Supabase Storage bucket and server-side S3 credentials; never enable public bucket access for resumes.

### 3. Deploy the API on Render

1. In Render, create or sync a Blueprint from the GitHub repository and review `render.yaml`. The Blueprint defines both the API web service and the React static site; the frontend publishes Vite's `dist` output. The repository pins Render's Python runtime to 3.11.9 in `.python-version` and the API's `PYTHON_VERSION` setting. If using a manually created backend service, set its `PYTHON_VERSION` environment variable to `3.11.9` and redeploy.
2. Enter the Supabase session-pooler connection string as `DATABASE_URL`.
3. Set `DJANGO_ALLOWED_HOSTS` to the backend hostname only, and set both `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` to the frontend HTTPS origin(s). For the current Render services, these values are:

   | Variable | Value |
   |---|---|
   | `DJANGO_ALLOWED_HOSTS` | `campus-placement-system-backend-z7rp.onrender.com` |
   | `CORS_ALLOWED_ORIGINS` | `https://campus-placement-system-yt2o.onrender.com` |
   | `CSRF_TRUSTED_ORIGINS` | `https://campus-placement-system-yt2o.onrender.com` |
   | Frontend `VITE_API_URL` | `https://campus-placement-system-backend-z7rp.onrender.com/api/` |

   `VITE_API_URL` belongs in the Render frontend service environment and requires a frontend rebuild after changes.
4. Render generates `DJANGO_SECRET_KEY`. Keep `DJANGO_DEBUG=false` and `PUBLIC_DEMO_MODE=true`.
5. Wait for the service health check at `/health/` and confirm the startup migration and demo seed complete.

The API uses WhiteNoise for static assets, HTTPS/proxy security settings, PostgreSQL, and private S3 storage. Resume downloads still go through the authenticated Django endpoint; the bucket must remain private.

If deploying the frontend as a separate Render Static Site instead of using the Blueprint, set root directory to `frontend`, build command to `npm ci && npm run build`, and **publish directory to `dist`** (not `build`). Set `VITE_API_URL=https://YOUR-RENDER-API.onrender.com/api/` in that site's environment before its build. `VITE_API_URL` is public browser configuration, not a secret.

### 4. Deploy the frontend on Vercel (alternative)

1. Import the same GitHub repository into Vercel and set the project root to `frontend`.
2. Add the build environment variable `VITE_API_URL=https://YOUR-RENDER-HOST.onrender.com/api/`.
3. Deploy. `frontend/vercel.json` sends client-side routes back to the React app.

### 5. Configure the daily reset workflow

In GitHub repository **Settings → Secrets and variables → Actions**, add these repository secrets:

| Secret | Value |
|---|---|
| `DATABASE_URL` | The same Supabase PostgreSQL session-pooler URL used by Render |
| `DJANGO_SECRET_KEY` | A private Django secret; it may be the Render value or a separate generated value |

The workflow runs daily and can also be started manually from the GitHub Actions page. It refuses to delete data unless public-demo mode is active, the database is PostgreSQL, the explicit reset confirmation is present, and every user belongs to the known demo account set. Unexpected accounts stop the reset for manual investigation. It then reseeds demo accounts and removes demo resume objects. GitHub Actions usage is subject to your account/repository allowance.

### Public demo logins

These are shared accounts for the intentionally disposable public sandbox; anyone can sign in and change demo records. Do not use the sandbox for private data.

| Role | Username | Password |
|---|---|---|
| Demo admin (not a superuser) | `demo.admin` | `AdminDemo!2026` |
| Student | `student.demo` through `student.demo10` | `StudentDemo!2026` |
| Recruiter | `recruiter.demo` through `recruiter.demo5` | `RecruiterDemo!2026` |

Public registration and resume uploads are disabled, and login attempts are rate-limited. The app contains synthetic sample students, recruiters, jobs, applications, interviews, and placement outcomes. The public admin account is deliberately shared and can moderate this demo data; it is not a private or production administrator. Do not enter real personal information into any shared demo account.

### Free-tier limits and privacy

This is a best-effort free-tier setup, not an uptime guarantee: Render free services can sleep, Supabase free projects have storage/database quotas and may pause after inactivity, and Vercel/GitHub usage is subject to their current plan limits. Check provider pricing and quotas before launch; none of these providers are controlled by this project. A paused Supabase project may require manual reactivation. Never add real student data or real resumes to the public sandbox.

---

## Running the Project

Open **two separate terminals**:

### Terminal 1 — Backend (Django)
```bash
cd backend
.\venv\Scripts\activate          # Windows
python manage.py runserver
```
Backend runs at: **http://localhost:8000**

### Terminal 2 — Frontend (React)
```bash
cd frontend
npm run dev
```
Frontend runs at: **http://localhost:5173**

To point the frontend at a different backend, create `frontend/.env.local` and set `VITE_API_URL` (for example, `VITE_API_URL=http://localhost:8000/api/`).

### Run checks

```bash
# Backend
python manage.py check
python manage.py test

# Frontend
npm run lint
# Set the API URL before creating a production build (PowerShell)
$env:VITE_API_URL="http://localhost:8000/api/"
npm run build
```

---

## Default Credentials

After running `python manage.py createsuperuser`, use those credentials to access:
- **Django Admin Panel**: http://localhost:8000/admin/
- **Admin Dashboard** (frontend): Log in at http://localhost:5173/login and navigate to the Admin Dashboard.

> **Note**: The Admin Dashboard API requires `is_staff=True`. Superuser accounts receive the admin application role automatically and cannot be suspended from the placement console.

---

## ML Engine Details

| Component | Technology | Purpose |
|---|---|---|
| Resume Parser | PyMuPDF | Extracts text from PDF resumes and matches skills from a predefined list |
| Recommendation Engine | Scikit-Learn TF-IDF + Cosine Similarity | Matches student skill profiles against job requirements, ranks by relevance score |

Skills are automatically extracted when a student uploads a resume via the Student Dashboard.

---

## License

This project was developed for academic purposes as part of a campus placement automation initiative.
