# scholastic-mcq

> MCQ Test Platform — FastAPI Backend

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=flat&logo=postgresql&logoColor=white)
![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=flat&logo=python&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat)

---

## Overview

**scholastic-mcq** is a REST API backend for a student MCQ test application. Students log in using their roll number, take tests assigned by an admin, and receive detailed results showing their score, skipped questions, and wrong answers with the correct ones.

---

## Tech Stack

| Package | Purpose |
|---|---|
| FastAPI | Web framework — async, auto-generates `/docs` Swagger UI |
| PostgreSQL | Primary database |
| SQLAlchemy 2.x | ORM — Python models map to DB tables |
| Alembic | Database migration management |
| Pydantic v2 | Request/response validation, built into FastAPI |
| passlib + bcrypt | Secure password hashing |
| python-jose | JWT token creation and verification |
| python-dotenv | Loads `.env` into environment variables |
| pandas + openpyxl | Seed script only — reads questions from Excel |

---

## Project Structure

```
scholastic_app/
├── main.py                  ← FastAPI app entry point
├── .env                     ← DB credentials & secret key (never commit)
├── requirements.txt
│
├── db/
│   ├── database.py          ← engine, SessionLocal, Base, get_db()
│   └── init_db.py           ← create_all() — run once
│
├── models/
│   └── models.py            ← all SQLAlchemy table definitions
│
├── schemas/
│   └── schemas.py           ← Pydantic request/response shapes
│
├── routers/
│   ├── auth.py              ← POST /auth/register, /auth/login
│   ├── admin.py             ← test & question management
│   └── student.py           ← take test, submit, view results
│
├── utils/
│   └── security.py          ← JWT + bcrypt helpers, get_current_student
│
└── seeds/
    ├── seed_questions.py    ← reads Excel → inserts chapters/topics/questions
    └── Book3.xlsx           ← source question data
```

---

## Database Schema

| Table | Purpose |
|---|---|
| `chapters` | Top-level subjects (Heredity, A.P., Gravitation) |
| `topics` | Sub-topics under each chapter |
| `questions` | Question text, 4 options, correct answer, difficulty |
| `students` | Student name, roll number, hashed password |
| `tests` | A named test with duration — created by admin |
| `test_questions` | Junction table: ordered questions inside a test |
| `test_attempts` | One student sitting one test — stores score, status, timestamps |
| `test_responses` | Per-question answer: chosen option, is_correct, is_skipped |

---

## Setup & Installation

### 1. Clone and create virtual environment

```bash
git clone https://github.com/yourname/scholastic-mcq.git
cd scholastic-mcq
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Create PostgreSQL database

```bash
sudo -u postgres psql
```

```sql
CREATE DATABASE scholastic;
CREATE USER admin WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE scholastic TO admin;
GRANT ALL ON SCHEMA public TO admin;
ALTER SCHEMA public OWNER TO admin;
\q
```

### 3. Configure .env

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+psycopg2://admin:yourpassword@localhost:5432/scholastic
SECRET_KEY=replace-this-with-a-long-random-string
```

> ⚠️ Never commit `.env` to git. Add it to `.gitignore`.

### 4. Create tables

```bash
python db/init_db.py
```

Expected output: `✓ All tables created.`

### 5. Seed questions from Excel

```bash
python seeds/seed_questions.py
```

Expected output: `✓ Seeded 37 questions across 3 chapters.`

### 6. Run the server

```bash
uvicorn main:app --reload
```

- API: http://127.0.0.1:8000
- Interactive docs: http://127.0.0.1:8000/docs

---

## API Endpoints

### Auth

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/auth/register` | Register a new student | Public |
| POST | `/auth/login` | Login and receive a JWT token | Public |

### Admin

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/admin/chapters` | List all chapters | Public (lock in prod) |
| GET | `/admin/questions` | List all questions with correct answers | Public (lock in prod) |
| POST | `/admin/tests` | Create a test and assign questions | Public (lock in prod) |
| GET | `/admin/tests` | List all tests | Public (lock in prod) |
| GET | `/admin/tests/{id}` | Get a test with its questions | Public (lock in prod) |

### Student

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/student/me` | Get logged-in student profile | JWT required |
| GET | `/student/tests` | List available tests | JWT required |
| GET | `/student/tests/{id}/start` | Start a test, get questions | JWT required |
| POST | `/student/tests/{id}/submit` | Submit answers, get results | JWT required |
| GET | `/student/results` | View all past attempt results | JWT required |

---

## Student Flow

1. **Register** → `POST /auth/register` with name, roll_number, password
2. **Login** → `POST /auth/login` → copy the `access_token` from response
3. **Authorize** → click 🔒 in `/docs`, paste the token
4. **Browse tests** → `GET /student/tests`
5. **Start test** → `GET /student/tests/{id}/start` → questions appear (no correct answers shown)
6. **Submit** → `POST /student/tests/{id}/submit` with your answers
7. **Results** → get score, skipped count, and each wrong answer with the correct one

---

## Example Payloads

### Submit answers

```json
POST /student/tests/1/submit
{
  "answers": [
    { "question_id": 1, "chosen_option": "option_a" },
    { "question_id": 2, "chosen_option": "option_c" },
    { "question_id": 3, "chosen_option": null }
  ]
}
```

> `null` = skipped question

### Result response

```json
{
  "score": 8,
  "total": 10,
  "skipped": 1,
  "wrong_answers": [
    {
      "question_id": 3,
      "question_text": "Which term of the A.P. 21, 42, 63... is 210?",
      "your_answer": "option_a",
      "correct_answer": "option_b"
    }
  ],
  "started_at": "2026-06-27T10:00:00",
  "finished_at": "2026-06-27T10:24:00"
}
```

---

## Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | Full PostgreSQL connection string |
| `SECRET_KEY` | Random string used to sign JWT tokens — keep secret |

---

## Quick Reference

| Task | Command |
|---|---|
| Start dev server | `uvicorn main:app --reload` |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Init DB tables | `python db/init_db.py` |
| Seed questions | `python seeds/seed_questions.py` |
| Connect to DB | `sudo -u postgres psql -d scholastic` |
| List tables | `\dt` (inside psql) |
| Count questions | `SELECT COUNT(*) FROM questions;` |

---

## Notes

- Admin routes are currently open — add an admin role/token before deploying
- A student can attempt each test only once — re-attempting returns 400
- Correct answers are never exposed to the student during the test, only in results
- If your password has special characters (like `@`), URL-encode them in `DATABASE_URL` — `@` becomes `%40`
- The seed script is idempotent — safe to re-run without duplicating data

---

*scholastic-mcq · Built with FastAPI + PostgreSQL*
