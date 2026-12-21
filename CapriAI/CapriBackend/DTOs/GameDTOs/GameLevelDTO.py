from typing import Any

from pydantic import BaseModel, Field

class GameLevelUpdateDTO(BaseModel):
    width: int = Field(gt=0)
    height: int = Field(gt=0)

    entities: list[dict[str, Any]]
    mechanics: dict[str, Any]

class GameLevelCreateDTO(BaseModel):
    task_id: int = Field(gt = 0)
    width: int = Field(gt = 0)
    height: int = Field(gt = 0)

    entities: list[dict[str, Any]]
    mechanics: dict[str, Any]

class GameLevelResponseDTO(BaseModel):
    id: int
    task_id: int
    width: int
    height: int

    entities: list[dict[str, Any]]
    mechanics: dict[str, Any]