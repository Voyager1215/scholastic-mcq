from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from db.database import engine, Base
import models.models  # noqa — registers all models

from routers import auth, admin, student

# create tables on startup (safe — skips existing tables)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Scholastic MCQ API",
    description="MCQ test backend — students login with roll number, take tests, get results.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(student.router)


@app.get("/", tags=["Health"])
def health():
    return {"status": "ok", "message": "Scholastic MCQ API is running"}