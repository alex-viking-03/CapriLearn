from pydantic import BaseModel, Field

from DTOs.GameDTOs.GameResultDTO import GameResultDTO

class CapriSubmissionDTO(BaseModel):
    user_id: int = Field(gt=0)
    task_id: int = Field(gt=0)
    content: str = Field(min_length=1, max_length=20000)
    game_result: GameResultDTO