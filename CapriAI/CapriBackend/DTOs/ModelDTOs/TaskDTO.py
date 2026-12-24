from pydantic import BaseModel, ConfigDict

class TaskDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lesson_id: int
    title: str
    description: str
    instructions: str
    starter_code: str
    order: int
    game_level_is_required: bool

class AddUpdateTaskDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lesson_id: int
    
    title: str
    description: str
    instructions: str
    starter_code: str
    order: int

    game_level_is_required: bool