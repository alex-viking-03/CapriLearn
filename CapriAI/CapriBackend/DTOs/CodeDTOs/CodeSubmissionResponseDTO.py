from pydantic import BaseModel

class CodeSubmissionResponseDTO(BaseModel):
    is_correct: bool
    passed_tests: int
    total_tests: int
    message: str