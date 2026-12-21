from pydantic import BaseModel, Field

from Enums.Verdict import Verdict
class CapriMessageRequestDTO(BaseModel):
    user_id: int = Field(gt=0)
    content: str = Field(min_length=1)

class CapriMessageResponseDTO(BaseModel):
    response: str
    verdict: Verdict | None = None