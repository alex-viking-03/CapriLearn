from pydantic import BaseModel, ConfigDict


class LessonWithProgressDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    description: str
    order: int
    is_completed: bool