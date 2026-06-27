from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from db.database import get_db
from models.models import Student
from schemas.schemas import StudentCreate, StudentLogin, StudentOut, TokenOut
from utils.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=StudentOut, status_code=201)
def register(data: StudentCreate, db: Session = Depends(get_db)):
    existing = db.query(Student).filter(Student.roll_number == data.roll_number).first()
    if existing:
        raise HTTPException(status_code=400, detail="Roll number already registered")

    student = Student(
        name=data.name,
        roll_number=data.roll_number,
        hashed_password=hash_password(data.password)
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@router.post("/login", response_model=TokenOut)
def login(data: StudentLogin, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.roll_number == data.roll_number).first()
    if not student or not verify_password(data.password, student.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid roll number or password"
        )

    token = create_access_token({"sub": str(student.id)})
    return TokenOut(
        access_token=token,
        student=StudentOut.model_validate(student)
    )