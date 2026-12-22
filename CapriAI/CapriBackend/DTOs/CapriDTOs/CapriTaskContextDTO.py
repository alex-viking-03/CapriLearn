from Enums.ProgrammingLanguages import ProgrammingLanguages
from pydantic import BaseModel, Field 

class CapriTaskContextDTO(BaseModel):
    task_id: int = Field(gt=0)
    task_title: str
    task_description: str
    task_instructions: str
    language: ProgrammingLanguages