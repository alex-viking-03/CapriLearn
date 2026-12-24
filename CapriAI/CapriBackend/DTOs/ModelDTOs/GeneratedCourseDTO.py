from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from Enums.ProgrammingLanguages import ProgrammingLanguages


class GameEntityType(str, Enum):
    PLAYER = "Player"
    WALL = "Wall"
    EXIT = "Exit"
    ITEM = "Item"


class GeneratedGameEntityDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, strict=True)

    id: int | None = Field(default=None, alias="Id")
    type: GameEntityType = Field(alias="Type")
    x: int = Field(ge=0, alias="X")
    y: int = Field(ge=0, alias="Y")

    @field_validator("type", mode="before")
    @classmethod
    def parse_entity_type(cls, value):
        if isinstance(value, GameEntityType):
            return value
        return GameEntityType(value)


class GeneratedGameMechanicsDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, strict=True)

    collect_items: bool = Field(default=True, alias="CollectItems")
    exit_requires_all_items: bool = Field(default=True, alias="ExitRequiresAllItems")
    wall_collision: bool = Field(default=True, alias="WallCollision")


class GeneratedGameLevelDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    width: int = Field(gt=0)
    height: int = Field(gt=0)
    entities: list[GeneratedGameEntityDTO] = Field(min_length=2)
    mechanics: GeneratedGameMechanicsDTO

    @model_validator(mode="after")
    def validate_level(self):
        explicit_ids = [entity.id for entity in self.entities if entity.id is not None and entity.id > 0]
        if len(explicit_ids) != len(set(explicit_ids)):
            raise ValueError("Explicit GameLevel entity IDs must be unique")
        if any(entity.x >= self.width or entity.y >= self.height for entity in self.entities):
            raise ValueError("GameLevel entity coordinates must be inside the level")
        if sum(entity.type == GameEntityType.PLAYER for entity in self.entities) != 1:
            raise ValueError("GameLevel must contain exactly one Player")
        if not any(entity.type == GameEntityType.EXIT for entity in self.entities):
            raise ValueError("GameLevel must contain an Exit")
        return self


class GeneratedLectureDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    title: str = Field(min_length=1, max_length=150)
    explanation: str = Field(min_length=20, max_length=20000)
    code_example: str | None = Field(default=None, max_length=20000)
    order: int = Field(ge=1)


class GeneratedTaskDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=20, max_length=20000)
    instructions: str = Field(min_length=1, max_length=10000)
    starter_code: str = Field(default="", max_length=20000)
    order: int = Field(ge=1)
    game_level: GeneratedGameLevelDTO | None = None

    game_level_is_required: bool

class GeneratedLessonDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1, max_length=10000)
    learning_goal: str = Field(min_length=1, max_length=2000)
    order: int = Field(ge=1)
    lectures: list[GeneratedLectureDTO] = Field(min_length=1, max_length=20)
    tasks: list[GeneratedTaskDTO] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def validate_child_order(self):
        for name, items in (("lectures", self.lectures), ("tasks", self.tasks)):
            orders = [item.order for item in items]
            if len(orders) != len(set(orders)) or set(orders) != set(range(1, len(orders) + 1)):
                raise ValueError(f"{name} order values must be unique and sequential")
        return self


class GeneratedCourseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1, max_length=20000)
    language: ProgrammingLanguages
    difficulty: int = Field(ge=1, le=5)
    lessons: list[GeneratedLessonDTO] = Field(min_length=1, max_length=30)

    @field_validator("language", mode="before")
    @classmethod
    def parse_language(cls, value):
        if isinstance(value, ProgrammingLanguages):
            return value
        return ProgrammingLanguages(value)

    @field_validator("title", "description")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Value cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_lesson_order(self):
        orders = [lesson.order for lesson in self.lessons]
        if len(orders) != len(set(orders)) or set(orders) != set(range(1, len(orders) + 1)):
            raise ValueError("Lesson order values must be unique and sequential")
        return self
