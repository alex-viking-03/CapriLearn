from pydantic import BaseModel, ConfigDict


class LessonDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    description: str
    order: int


class AddUpdateLessonDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    course_id: int

    title: str
    description: str
    order: int
