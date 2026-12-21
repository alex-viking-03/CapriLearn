from pydantic import BaseModel

class LessonProgressResponseDTO(BaseModel):
    id: int
    course_id: int
    title: str
    description: str
    order: int
    is_completed: bool
    is_next: bool