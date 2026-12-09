from pydantic import BaseModel, Field
from Enums.Verdict import Verdict

class CodeReviewViolationDTO(BaseModel):
    requirement: str
    reason: str

class CodeReviewResultDTO(BaseModel):
    verdict: Verdict
    explanation: str
    violations: list[CodeReviewViolationDTO] = Field(default_factory=list)