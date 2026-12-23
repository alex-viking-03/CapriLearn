from pydantic import BaseModel, ConfigDict, Field

from DTOs.GameDTOs.GameResultDTO import GameResultDTO

class CapriSubmissionDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: int = Field(gt=0)
    content: str = Field(min_length=1, max_length=20000)
    game_result: GameResultDTO
