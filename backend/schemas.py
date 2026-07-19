from pydantic import BaseModel, ConfigDict, EmailStr, StrictInt, StrictStr
from typing import Optional, List
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    username: str
    password: str


class LearningContextUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    subject: StrictStr
    path_id: StrictInt

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime

    class Config:
        orm_mode = True

class QuestionCreate(BaseModel):
    title: str
    content: str
    question_type: str
    difficulty: str
    subject: str
    category: Optional[str] = None
    options: Optional[str] = None
    correct_answer: str
    explanation: str

class QuestionResponse(BaseModel):
    id: int
    title: str
    content: str
    question_type: str
    difficulty: str
    subject: str
    category: Optional[str] = None
    ai_generated: bool = False
    source_topic: Optional[str] = None
    options: Optional[str] = None
    created_at: datetime

    class Config:
        orm_mode = True

class QuestionWithAnswer(QuestionResponse):
    correct_answer: str
    explanation: str

class PracticeSubmit(BaseModel):
    question_id: int
    user_answer: str
    time_spent: int

class PracticeResponse(BaseModel):
    id: int
    question_id: int
    user_answer: str
    is_correct: bool
    ai_analysis: Optional[str] = None
    created_at: datetime

    class Config:
        orm_mode = True

class LearningProgressResponse(BaseModel):
    id: int
    subject: str
    total_questions: int
    correct_count: int
    accuracy_rate: float
    weak_points: Optional[str] = None
    recommendations: Optional[str] = None
    updated_at: datetime

    class Config:
        orm_mode = True
