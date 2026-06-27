from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

from db.database import get_db
from models.models import (
    Test, TestQuestion, Question, TestAttempt,
    TestResponse, TestStatusEnum
)
from schemas.schemas import (
    TestOut, TestWithQuestionsOut, SubmitAttemptIn,
    AttemptResultOut, WrongAnswerOut, StudentOut
)
from utils.security import get_current_student

router = APIRouter(prefix="/student", tags=["Student"])


@router.get("/me", response_model=StudentOut)
def get_me(current_student=Depends(get_current_student)):
    """Get logged-in student's profile."""
    return current_student


@router.get("/tests", response_model=List[TestOut])
def list_available_tests(
    db: Session = Depends(get_db),
    current_student=Depends(get_current_student)
):
    """List all tests available to the student."""
    return db.query(Test).all()


@router.get("/tests/{test_id}/start", response_model=TestWithQuestionsOut)
def start_test(
    test_id: int,
    db: Session = Depends(get_db),
    current_student=Depends(get_current_student)
):
    """
    Student starts a test. Creates a TestAttempt record (in_progress).
    Returns the questions WITHOUT correct answers.
    """
    test = db.query(Test).filter(Test.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    # check if student already has a completed attempt
    existing = db.query(TestAttempt).filter(
        TestAttempt.student_id == current_student.id,
        TestAttempt.test_id == test_id,
        TestAttempt.status == TestStatusEnum.completed
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You have already completed this test")

    # create or reuse an in_progress attempt
    attempt = db.query(TestAttempt).filter(
        TestAttempt.student_id == current_student.id,
        TestAttempt.test_id == test_id,
        TestAttempt.status == TestStatusEnum.in_progress
    ).first()

    if not attempt:
        attempt = TestAttempt(
            student_id=current_student.id,
            test_id=test_id,
            status=TestStatusEnum.in_progress,
            started_at=datetime.utcnow()
        )
        db.add(attempt)
        db.commit()

    # return questions without correct answers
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


@router.post("/tests/{test_id}/submit", response_model=AttemptResultOut)
def submit_test(
    test_id: int,
    data: SubmitAttemptIn,
    db: Session = Depends(get_db),
    current_student=Depends(get_current_student)
):
    """
    Student submits answers. Calculates score, saves responses,
    marks which were skipped or wrong.
    """
    # find the in_progress attempt
    attempt = db.query(TestAttempt).filter(
        TestAttempt.student_id == current_student.id,
        TestAttempt.test_id == test_id,
        TestAttempt.status == TestStatusEnum.in_progress
    ).first()
    if not attempt:
        raise HTTPException(
            status_code=400,
            detail="No active attempt found. Start the test first."
        )

    # get all questions in this test
    questions = (
        db.query(Question)
        .join(TestQuestion, TestQuestion.question_id == Question.id)
        .filter(TestQuestion.test_id == test_id)
        .all()
    )
    question_map = {q.id: q for q in questions}

    # build answer map from submission
    answer_map = {a.question_id: a.chosen_option for a in data.answers}

    score = 0
    skipped = 0
    wrong_answers = []

    for q in questions:
        chosen = answer_map.get(q.id)
        is_skipped = chosen is None
        is_correct = (not is_skipped) and (chosen.value == q.correct_option.value)

        if is_skipped:
            skipped += 1
        elif is_correct:
            score += 1
        else:
            wrong_answers.append(WrongAnswerOut(
                question_id=q.id,
                question_text=q.text,
                your_answer=chosen,
                correct_answer=q.correct_option
            ))

        db.add(TestResponse(
            attempt_id=attempt.id,
            question_id=q.id,
            chosen_option=chosen,
            is_correct=is_correct,
            is_skipped=is_skipped,
            answered_at=datetime.utcnow()
        ))

    # finalise attempt
    attempt.score = score
    attempt.status = TestStatusEnum.completed
    attempt.finished_at = datetime.utcnow()
    db.commit()

    return AttemptResultOut(
        attempt_id=attempt.id,
        test_title=attempt.test.title,
        student_name=current_student.name,
        score=score,
        total=len(questions),
        skipped=skipped,
        wrong_answers=wrong_answers,
        started_at=attempt.started_at,
        finished_at=attempt.finished_at
    )


@router.get("/results", response_model=List[AttemptResultOut])
def my_results(
    db: Session = Depends(get_db),
    current_student=Depends(get_current_student)
):
    """Get all completed attempts for the logged-in student."""
    attempts = db.query(TestAttempt).filter(
        TestAttempt.student_id == current_student.id,
        TestAttempt.status == TestStatusEnum.completed
    ).all()

    results = []
    for attempt in attempts:
        questions = (
            db.query(Question)
            .join(TestQuestion, TestQuestion.question_id == Question.id)
            .filter(TestQuestion.test_id == attempt.test_id)
            .all()
        )
        wrong_answers = []
        skipped = 0
        for resp in attempt.responses:
            if resp.is_skipped:
                skipped += 1
            elif not resp.is_correct:
                q = question_map = {q.id: q for q in questions}.get(resp.question_id)
                if q:
                    wrong_answers.append(WrongAnswerOut(
                        question_id=q.id,
                        question_text=q.text,
                        your_answer=resp.chosen_option,
                        correct_answer=q.correct_option
                    ))

        results.append(AttemptResultOut(
            attempt_id=attempt.id,
            test_title=attempt.test.title,
            student_name=current_student.name,
            score=attempt.score,
            total=len(questions),
            skipped=skipped,
            wrong_answers=wrong_answers,
            started_at=attempt.started_at,
            finished_at=attempt.finished_at
        ))

    return results