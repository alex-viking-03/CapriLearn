from pydantic import BaseModel, ConfigDict, Field

from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult

class CapriSubmissionDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: int = Field(gt=0)
    content: str = Field(min_length=1, max_length=20000)
    execution_result: CodeExecutionResult | None = None
    game_result: GameResultDTO | None = None
