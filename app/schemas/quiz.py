from pydantic import BaseModel, Field
from typing import Literal

class QuizStartRequest(BaseModel):
    count: int = Field(default=10, ge=1, le=50)
    difficulty: Literal["all", "junior", "middle", "advanced"] = "all"
    categories: list[str] = []
    include_seen: bool = True
    mode: Literal["mixed", "category", "blitz", "challenge", "interview", "review"] = "mixed"

class AnswerRequest(BaseModel):
    question_id: str
    selected_option: str = Field(pattern="^[A-D]$")
