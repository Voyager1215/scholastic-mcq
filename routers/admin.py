from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from db.database import get_db
from models.models import Test, TestQuestion, Question, Chapter, Topic
from schemas.schemas import TestCreate, TestOut, TestWithQuestionsOut, QuestionWithAnswerOut, ChapterOut

router = APIRouter(prefix="/admin", tags=["Admin"])

# NOTE: In production, protect these routes with an admin token/role.
# For now they are open for easy testing.


@router.post("/tests", response_model=TestOut, status_code=201)
def create_test(data: TestCreate, db: Session = Depends(get_db)):
    """Admin creates a test and picks which questions go in it."""
    # validate all question IDs exist
    questions = db.query(Question).filter(Question.id.in_(data.question_ids)).all()
    if len(questions) != len(data.question_ids):
        raise HTTPException(status_code=404, detail="One or more question IDs not found")

    test = Test(
        title=data.title,
        description=data.description,
        duration_minutes=data.duration_minutes
    )
    db.add(test)
    db.flush()

    for order, q_id in enumerate(data.question_ids, start=1):
        db.add(TestQuestion(test_id=test.id, question_id=q_id, order=order))

    db.commit()
    db.refresh(test)
    return test


@router.get("/tests", response_model=List[TestOut])
def list_tests(db: Session = Depends(get_db)):
    return db.query(Test).all()


@router.get("/tests/{test_id}", response_model=TestWithQuestionsOut)
def get_test(test_id: int, db: Session = Depends(get_db)):
    test = db.query(Test).filter(Test.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    ordered_qs = (
        db.query(Question)
        .join(TestQuestion, TestQuestion.question_id == Question.id)
        .filter(TestQuestion.test_id == test_id)
        .order_by(TestQuestion.order)
        .all()
    )
    return TestWithQuestionsOut(
        id=test.id,
        title=test.title,
        description=test.description,
        duration_minutes=test.duration_minutes,
        questions=ordered_qs
    )


@router.get("/questions", response_model=List[QuestionWithAnswerOut])
def list_all_questions(
    chapter_id: int = None,
    db: Session = Depends(get_db)
):
    """List all questions with correct answers — for admin to pick when building a test."""
    q = db.query(Question)
    if chapter_id:
        q = q.join(Topic).filter(Topic.chapter_id == chapter_id)
    return q.all()


@router.get("/chapters", response_model=List[ChapterOut])
def list_chapters(db: Session = Depends(get_db)):
    return db.query(Chapter).all()