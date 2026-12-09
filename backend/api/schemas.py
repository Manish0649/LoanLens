from pydantic import BaseModel, Field


class CaseQuestion(BaseModel):
    question: str = Field(min_length=2, max_length=4000)


class ConversationAnswer(BaseModel):
    case_id: str
    answer: str
