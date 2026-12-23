from pydantic import BaseModel, ConfigDict, Field

class CapriAIRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: int = Field(gt = 0)
    code: str = Field(min_length=1, max_length=20000)
    task_condition: str | None = None
    error_message: str | None = None
    stdout: str | None = None

class CapriAIResponseDTO(BaseModel):
    conversation_id: int = Field(gt = 0)
    message: str
