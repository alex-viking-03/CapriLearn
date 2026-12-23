from pydantic import BaseModel, ConfigDict, Field

from Enums.Verdict import Verdict
class CapriMessageRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)

class CapriMessageResponseDTO(BaseModel):
    response: str
    verdict: Verdict | None = None
