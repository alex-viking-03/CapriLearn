from pydantic import BaseModel, Field
from Enums.CapriEventType import CapriEventType

class CapriEvent(BaseModel):
    type: CapriEventType
    data: dict = Field(default_factory=dict)