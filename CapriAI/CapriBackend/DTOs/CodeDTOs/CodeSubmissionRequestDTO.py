from pydantic import BaseModel, ConfigDict, Field

class CodeSubmissionRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=20000)
