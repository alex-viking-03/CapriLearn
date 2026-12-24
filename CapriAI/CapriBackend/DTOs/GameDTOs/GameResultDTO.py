from pydantic import BaseModel


class GameResultDTO(BaseModel):
    is_success: bool
    status: str
    output: str = ""
    stderr: str = ""
    error_message: str | None = None
