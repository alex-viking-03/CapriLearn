from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from DTOs.ModelDTOs.GeneratedCourseDTO import GeneratedCourseDTO


class GenerateCourseDraftRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    request: str = Field(min_length=10, max_length=8000)
    language: str = Field(min_length=1, max_length=50)
    difficulty: int = Field(ge=1, le=5)
    target_audience: str = Field(min_length=1, max_length=500)
    lesson_count: int = Field(ge=1, le=30)
    additional_requirements: str = Field(default="", max_length=4000)


class ReviseCourseDraftRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    course: GeneratedCourseDTO
    request: str = Field(min_length=3, max_length=8000)
    target_audience: str = Field(min_length=1, max_length=500)


class CourseSubmissionRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    course: GeneratedCourseDTO


class CourseDraftResultDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal["ready", "needs_clarification", "out_of_scope", "unsupported_language"]
    message: str = Field(min_length=1, max_length=4000)
    course: GeneratedCourseDTO | None = None

    @model_validator(mode="after")
    def validate_course_presence(self):
        if (self.status == "ready") != (self.course is not None):
            raise ValueError("A course is required only for ready results")
        return self


class CourseSubmissionResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    author_id: int
    status: str
    course: GeneratedCourseDTO
