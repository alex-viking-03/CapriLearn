from pydantic import BaseModel


class GameResultDTO(BaseModel):
    is_success: bool
    status: str
    output: str = ""