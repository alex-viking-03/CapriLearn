from pydantic import BaseModel, ConfigDict, Field

from Enums.ProgrammingLanguages import ProgrammingLanguages
from Enums.CourseStatus import CourseStatus

class AddUpdateCourseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1)
    language: ProgrammingLanguages
    difficulty: int = Field(ge=1)

class CourseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title:str
    description: str
    language: str
    difficulty: int
    author_id: int | None
    status: CourseStatus
