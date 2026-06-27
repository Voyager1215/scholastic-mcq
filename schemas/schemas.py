from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ── Enums ──────────────────────────────────────────────────────────────────────

class OptionEnum(str, Enum):
    option_a = "option_a"
    option_b = "option_b"
    option_c = "option_c"
    option_d = "option_d"


# ── Student ────────────────────────────────────────────────────────────────────

class StudentCreate(BaseModel):
    name: str
    roll_number: str
    password: str


class StudentLogin(BaseModel):
    roll_number: str
    password: str


class StudentOut(BaseModel):
    id: int
    name: str
    roll_number: str

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    student: StudentOut


# ── Chapter / Topic ────────────────────────────────────────────────────────────

class ChapterOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class TopicOut(BaseModel):
    id: int
    name: str
    chapter: ChapterOut

    model_config = {"from_attributes": True}


# ── Question ───────────────────────────────────────────────────────────────────

class QuestionOut(BaseModel):
    id: int
    text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str

    model_config = {"from_attributes": True}


# same but with the correct answer — for admin/results only
class QuestionWithAnswerOut(QuestionOut):
    correct_option: OptionEnum


# ── Test ───────────────────────────────────────────────────────────────────────

class TestCreate(BaseModel):
    title: str
    description: Optional[str] = None
    duration_minutes: int = 30
    question_ids: List[int]


class TestOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    duration_minutes: int

    model_config = {"from_attributes": True}


class TestWithQuestionsOut(TestOut):
    questions: List[QuestionOut]


# ── Attempt ────────────────────────────────────────────────────────────────────

class AnswerIn(BaseModel):
    question_id: int
    chosen_option: Optional[OptionEnum] = None   # None = skipped


class SubmitAttemptIn(BaseModel):
    answers: List[AnswerIn]


# ── Result ─────────────────────────────────────────────────────────────────────

class WrongAnswerOut(BaseModel):
    question_id: int
    question_text: str
    your_answer: Optional[OptionEnum]
    correct_answer: OptionEnum

    model_config = {"from_attributes": True}


class AttemptResultOut(BaseModel):
    attempt_id: int
    test_title: str
    student_name: str
    score: int
    total: int
    skipped: int
    wrong_answers: List[WrongAnswerOut]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]

    model_config = {"from_attributes": True}