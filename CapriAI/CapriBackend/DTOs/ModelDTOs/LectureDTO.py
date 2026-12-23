from pydantic import BaseModel, ConfigDict

class LectureDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lesson_id: int
    title: str
    explanation: str
    code_example: str | None
    order: int

class AddUpdateLectureDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lesson_id: int
    title: str
    explanation: str
    code_example: str | None = None
    order: int
