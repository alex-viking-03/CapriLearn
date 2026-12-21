
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LessonProgressDTO(BaseModel):
    id: int
    user_id: int
    lesson_id: int
    started_at: datetime
    completed_at: datetime | None
    is_completed: bool

    model_config = ConfigDict(from_attributes=True)
