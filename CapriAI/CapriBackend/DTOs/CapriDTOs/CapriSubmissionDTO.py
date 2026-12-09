from pydantic import BaseModel, Field

class CapriSubmissionDTO(BaseModel):
    user_id: int = Field(gt=0)
    task_id: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=20000)