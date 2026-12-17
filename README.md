# AskHub

AskHub is a full-stack, Stack Overflow-style Developer Q&A web application built with **React (Vite)**, **Flask REST API**, **SQLAlchemy** (SQLite for local development, PostgreSQL-ready), and **scikit-learn** for real-time duplicate question detection and tag recommendations—with zero paid or third-party API keys required.

---

## Features

1. **JWT Authentication & Token Revocation**
   - Register, log in (via username or email), and log out (`/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me`).
   - Passwords hashed with Werkzeug (`scrypt`/`pbkdf2`) and JWT tokens tracked via `jti` revocation on logout.
2. **Questions CRUD, Search & Tag Filtering**
   - Create, edit, and delete questions (author-only authorization enforced).
   - Search questions by keyword (`?q=`), filter by tag (`?tag=`), and sort by `newest`, `votes`, or `unanswered`.
3. **Answers & Accepted Answer**
   - Post, edit, and delete answers.
   - Question authors can mark (or toggle) one answer as **Accepted**, automatically pinning it to the top.
4. **Upvoting & Downvoting**
   - Upvote (`+1`) and downvote (`-1`) both questions and answers.
   - Strictly one vote per user per post, with click-again toggle and vote switching.
5. **ML Duplicate Question Detection (`/api/similar`)**
   - As a user types a new question title, AskHub computes **TF-IDF + cosine similarity** (`scikit-learn`) against existing questions and surfaces potential duplicates in real time.
6. **ML Tag Suggestions (`/api/suggest-tags`)**
   - Analyzes the question title and body using TF-IDF similarity against existing tagged questions and curated topic profiles to recommend relevant tags with one-click selection.
7. **Responsive Developer UI**
   - Clean layout with loading skeletons, error banners, empty states, inline code & fenced code-block rendering, and mobile-friendly navigation.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 19, Vite 6, React Router, Lucide Icons, Vanilla CSS |
| **Backend** | Python 3.13, Flask 3.1, Flask-SQLAlchemy, Flask-CORS, PyJWT, Gunicorn |
| **Database** | SQLite (development default), PostgreSQL-ready via `DATABASE_URL` (`psycopg2-binary`) |
| **Machine Learning** | `scikit-learn` (`TfidfVectorizer` + `cosine_similarity`) |
| **Testing & Packaging** | `pytest`, Docker & Docker Compose, Nginx |

---

## Project Structure

```text
AskHub/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── config.py
│   ├── requirements.txt
│   ├── run.py
│   ├── seed.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── auth_utils.py
│   │   ├── extensions.py
│   │   ├── ml.py
│   │   ├── models.py
│   │   └── routes/
│   │       ├── answers.py
│   │       ├── auth.py
│   │       ├── ml.py
│   │       ├── questions.py
│   │       └── votes.py
│   └── tests/
│       ├── conftest.py
│       ├── test_api.py
│       └── test_ml.py
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── api/client.js
        ├── components/
        ├── context/AuthContext.jsx
        ├── pages/
        └── styles.css
```

---

## Getting Started (Local Development)

### 1. Environment Setup

Copy `.env.example` to `.env` (and customize secrets before deploying):

```bash
cp .env.example .env
```

### 2. Backend Setup (Flask + SQLite + scikit-learn)

```bash
cd backend
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Seed the database with sample users, questions, answers, and votes:

```bash
python seed.py
```

> **Demo accounts created by `seed.py`** (password for all: `password123`):
> - `shreyshi` (`shreyshi@askhub.dev`)
> - `alex_dev` (`alex@askhub.dev`)
> - `maya_ml` (`maya@askhub.dev`)
> - `sam_ops` (`sam@askhub.dev`)

Start the Flask server (runs on `http://localhost:5000`):

```bash
python run.py
```

### 3. Frontend Setup (React + Vite)

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Visit **`http://localhost:5173`** in your browser. Vite proxies `/api/*` requests directly to `http://localhost:5000`.

---

## Running Tests

Run the `pytest` suite (API endpoints + scikit-learn similarity & tag suggestion unit tests):

```bash
cd backend
.\.venv\Scripts\pytest.exe -v
```

Build-check the frontend production bundle:

```bash
cd frontend
npm run build
```

---

## Docker Setup

Run both the Flask backend and Nginx-served React frontend with one command:

```bash
docker compose up --build
```

- App UI: `http://localhost:5173`
- API Health Check: `http://localhost:5000/api/health`

To seed sample data inside the running container:

```bash
docker compose exec backend python seed.py
```

### Switching to PostgreSQL

Set `DATABASE_URL` in `.env` (for example, `postgresql+psycopg2://postgres:password@localhost:5432/askhub`) and restart the backend. SQLAlchemy will automatically initialize the schema against PostgreSQL.

---

## API Overview

| Method & Endpoint | Description | Auth |
| --- | --- | --- |
| `GET /api/health` | Service health check | No |
| `POST /api/auth/register` | Register a new user & return JWT | No |
| `POST /api/auth/login` | Log in with username/email & password | No |
| `POST /api/auth/logout` | Revoke active JWT | Yes |
| `GET /api/auth/me` | Get authenticated user profile | Yes |
| `GET /api/questions` | List questions (`?q=`, `?tag=`, `?sort=`, `?page=`) | No |
| `POST /api/questions` | Create a question | Yes |
| `GET /api/questions/:id` | Get question details & sorted answers | No |
| `PUT /api/questions/:id` | Edit question (author only) | Yes |
| `DELETE /api/questions/:id` | Delete question (author only) | Yes |
| `POST /api/questions/:id/answers` | Post an answer | Yes |
| `PUT /api/answers/:id` | Edit answer (author only) | Yes |
| `DELETE /api/answers/:id` | Delete answer (author only) | Yes |
| `POST /api/answers/:id/accept` | Accept / unaccept answer (question author only) | Yes |
| `POST /api/questions/:id/vote` | Upvote (`1`), downvote (`-1`), or clear (`0`) | Yes |
| `POST /api/answers/:id/vote` | Upvote (`1`), downvote (`-1`), or clear (`0`) | Yes |
| `GET\|POST /api/similar` | TF-IDF similar existing questions | No |
| `GET\|POST /api/suggest-tags` | ML tag suggestions from title & body | No |

---

## Screenshots

> Add screenshots under `docs/screenshots/` once captured from the running app.

| View | Screenshot Placeholder |
| --- | --- |
| Question Feed & Tag Filters | `![Question Feed](docs/screenshots/feed.png)` |
| Live Similar Questions & ML Tag Suggestions | `![Ask Question ML](docs/screenshots/ask-ml.png)` |
| Question Detail, Voting & Accepted Answer | `![Question Detail](docs/screenshots/detail.png)` |
