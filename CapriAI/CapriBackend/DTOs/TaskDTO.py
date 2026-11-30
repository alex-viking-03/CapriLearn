from pydantic import BaseModel, ConfigDict

class TaskDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lecture_id: int
    title: str
    description: str
    instructions: str
    starter_code: str
    order: int

class AddUpdateTaskDTO(BaseModel):
    lecture_id: int
    
    title: str
    description: str
    instructions: str
    starter_code: str
    order: int