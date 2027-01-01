# CampusPulse

> Discover. Connect. Explore.

CampusPulse is a full-stack campus wayfinding app. Students can browse approved places, submit new ones for moderation, write reviews, bookmark favorites, and plan visits. Admins approve or reject submissions and manage categories.

The backend is a Flask REST API (PostgreSQL, JWT authentication, role-based authorization, signed Cloudinary uploads). The frontend is a React single-page application built with Vite. The two apps communicate over HTTP.

---

## Features

- JWT authentication (register/login) with scrypt password hashes
- Role-based authorization for student and admin actions
- Browse, search, filter, and paginate approved places
- Place submission with admin approval
- Reviews and star ratings, with average rating per place
- Bookmarks and visit plans
- User profiles
- Signed direct-to-Cloudinary image uploads with type and size checks
- Login rate limiting
- Protected frontend routes and admin-only pages

---

## Technology Stack

### Backend
- Python, Flask, Flask-RESTful
- Flask-SQLAlchemy, Flask-Migrate
- Flask-JWT-Extended
- Flask-CORS, Flask-Limiter
- Cloudinary (signed uploads)
- Gunicorn

### Frontend
- React + Vite
- React Router
- Fetch API
- React Context API
- Plain CSS

### Database
- PostgreSQL

### Deployment
- Backend + Database → Render (`render.yaml`)
- Frontend → Vercel (`frontend/vercel.json`)

This recovery branch does not deploy the app.

---

## Architecture

```
CAMPUSPULSE/
├── backend/
│   ├── app/                 # Flask application factory, models, resources
│   ├── migrations/          # Alembic history
│   ├── tests/               # pytest suite
│   ├── seed.py              # local/demo data loader (env-gated)
│   ├── run.py
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   ├── vercel.json
│   └── package.json
├── .github/workflows/ci.yml
├── render.yaml
└── README.md
```

The API owns authentication, authorization, validation, and persistence. The browser stores the access token in `localStorage` and sends it as `Authorization: Bearer <token>`. Image bytes never pass through Flask: the API issues a short-lived Cloudinary signature after checking file type and size, then the browser uploads directly to Cloudinary.

---

## Installation

```bash
git clone <repo-url>
cd CAMPUSPULSE
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

`requirements.txt` is the production set. `requirements-dev.txt` adds pytest and pip-audit.

### Frontend

```bash
cd frontend
npm install
```

---

## Environment Variables

Neither `.env` file is committed. Copy the example files and fill in real values.

### Backend — `backend/.env` (from `backend/.env.example`)

```
FLASK_APP=run.py
FLASK_ENV=development

SECRET_KEY=replace-with-a-long-random-secret
JWT_SECRET_KEY=replace-with-a-different-long-random-secret
JWT_ACCESS_TOKEN_MINUTES=15

DATABASE_URL=postgresql://username:password@localhost:5432/campuspulse_db

FRONTEND_URL=http://localhost:5173

CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret

SEED_ADMIN_PASSWORD=replace-with-a-local-admin-password
SEED_STUDENT_PASSWORD=replace-with-a-local-student-password
```

`FRONTEND_URL` is the CORS allow-list. In production it must be the real frontend origin.

Cloudinary credentials are required for image uploads. The API secret stays on the server.

### Frontend — `frontend/.env` (from `frontend/.env.example`)

```
VITE_API_URL=http://127.0.0.1:5000
```

On Vercel, set `VITE_API_URL` to the live backend URL.

---

## Database Setup

```bash
sudo -u postgres psql
CREATE DATABASE campuspulse_db;
CREATE USER campuspulse_user WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE campuspulse_db TO campuspulse_user;
\c campuspulse_db
GRANT ALL ON SCHEMA public TO campuspulse_user;
ALTER DATABASE campuspulse_db OWNER TO campuspulse_user;
\q
```

Set `DATABASE_URL` to match.

---

## Migrations

```bash
cd backend
source .venv/bin/activate
flask db upgrade
```

---

## Seeding

Seeding is for local or explicitly allowed demo environments. It is refused when `FLASK_ENV=production` or `RENDER` is set, unless `ALLOW_SEED=true`.

Set demo passwords in the environment; they are not stored in this repository:

```bash
export SEED_ADMIN_PASSWORD='choose-a-local-admin-password'
export SEED_STUDENT_PASSWORD='choose-a-local-student-password'
python seed.py
```

The script creates admin users `admin` and `superadmin`, plus student users `jane_doe`, `john_smith`, `alice_wanjiru`, `brian_kiptoo`, `faith_njeri`, `kevin_otieno`, `grace_cherono`, and `daniel_kamau`. Admin accounts use `SEED_ADMIN_PASSWORD`. Student accounts use `SEED_STUDENT_PASSWORD`. Both values must be at least 8 characters.

The seed also loads categories, places, reviews, visit plans, and bookmarks. Re-running `seed.py` clears existing rows first.

If this project was previously seeded with published demo passwords, rotate those accounts in any live database. This recovery does not rotate production credentials.

---

## Running the Backend

```bash
cd backend
source .venv/bin/activate
python run.py
```

The API listens on `http://127.0.0.1:5000`. Debug mode stays off unless `FLASK_DEBUG=1` is set for local work.

---

## Running the Frontend

```bash
cd frontend
npm run dev
```

The UI listens on `http://localhost:5173`.

---

## Tests

One command per side:

```bash
# Backend API tests (from backend/, with the virtualenv active)
pytest

# Frontend smoke tests (from frontend/)
npm test
```

The backend suite covers registration and login, JWT expiry, role checks including forbidden cases, place/category/review/bookmark/visit-plan/profile CRUD, upload signature validation with Cloudinary mocked, and common validation errors. It uses an in-memory SQLite database and does not need Cloudinary or PostgreSQL.

The frontend smoke test renders the signed-out shell and checks client-side image validation.

CI runs both suites, the frontend production build, pip-audit, and npm audit.

---

## API Endpoints

All routes are prefixed `/api`, return JSON, and errors follow `{"error": "message"}`.

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | — | Create a student account |
| POST | `/auth/login` | — | Log in, returns a JWT |
| GET | `/auth/me` | Required | Current user's data |
| GET | `/categories` | — | List categories |
| POST | `/categories` | Admin | Create a category |
| GET | `/categories/:id` | — | Get one category |
| PUT | `/categories/:id` | Admin | Update a category |
| DELETE | `/categories/:id` | Admin | Delete a category |
| GET | `/places` | — | List approved places (`page`, `per_page`, `category_id`, `search`) |
| POST | `/places` | Required | Submit a place (status: Pending) |
| GET | `/places/:id` | Optional | Approved places are public; pending/rejected are owner/admin only |
| PUT | `/places/:id` | Owner/Admin | Update a place |
| DELETE | `/places/:id` | Owner/Admin | Delete a place |
| GET | `/places/mine` | Required | Places you submitted |
| GET | `/places/pending` | Admin | Pending submissions |
| POST | `/places/:id/approve` | Admin | Approve a place |
| POST | `/places/:id/reject` | Admin | Reject a place |
| GET | `/places/:id/reviews` | — | List reviews for an approved place |
| POST | `/places/:id/reviews` | Required | Post a review (rating 1–5) |
| PUT | `/reviews/:id` | Owner | Edit your review |
| DELETE | `/reviews/:id` | Owner/Admin | Delete a review |
| GET | `/visit-plans` | Required | Your visit plans |
| POST | `/visit-plans` | Required | Create a visit plan |
| PUT | `/visit-plans/:id` | Owner | Update status/notes |
| DELETE | `/visit-plans/:id` | Owner | Delete a visit plan |
| GET | `/bookmarks` | Required | Your bookmarks |
| POST | `/bookmarks` | Required | Bookmark a place |
| DELETE | `/bookmarks/:id` | Owner | Remove a bookmark |
| GET | `/profile` | Required | Your profile |
| PUT | `/profile` | Required | Update your profile |
| POST | `/uploads/signature` | Required | Signed Cloudinary upload params after type/size checks |

---

## Security notes

- Access tokens expire after 15 minutes. There is no refresh-token flow yet.
- Login is limited to 5 requests per minute per client address.
- Passwords are stored with Werkzeug scrypt hashes.
- Production requires `SECRET_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL`, and `FRONTEND_URL`.
- `python run.py` does not enable the debugger unless `FLASK_DEBUG` is set, and never in production.
- Seed demo accounts cannot be created in production unless `ALLOW_SEED=true`.

---

## Deployment

**Backend (Render):** `render.yaml` defines the web service and PostgreSQL database. Set `FRONTEND_URL` and the Cloudinary variables in the Render dashboard. The start command runs `flask db upgrade` before Gunicorn.

**Frontend (Vercel):** set the root directory to `frontend` and `VITE_API_URL` to the backend URL. `frontend/vercel.json` rewrites SPA routes to `index.html`.

Do not run `seed.py` against production unless you intentionally set `ALLOW_SEED=true` and unique seed passwords.

---

## Current status

Implemented and covered by automated tests: auth, roles, core CRUD, reviews, upload validation, CI.

Still open:
- JWT refresh tokens
- Live Cloudinary upload verification (needs real Cloudinary credentials)
- A dedicated "is this place bookmarked" endpoint

---

## Contributors

- **Charity Jepkoech** — full-stack development student
