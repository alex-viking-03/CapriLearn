from pydantic import BaseModel, Field, field_validator
from Enums.Verdict import Verdict

class CodeReviewViolationDTO(BaseModel):
    requirement: str
    reason: str

class CodeReviewResultDTO(BaseModel):
    verdict: Verdict
    explanation: str
    violations: list[CodeReviewViolationDTO] = Field(default_factory=list)

    @field_validator("verdict", mode="before")
    @classmethod
    def normalize_verdict(cls, value):
        return value.capitalize() if isinstance(value, str) else value