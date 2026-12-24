from typing import Any

from pydantic import BaseModel, Field, model_validator


def _get_ci(data: dict[str, Any], name: str, default: Any = None) -> Any:
    return next((value for key, value in data.items() if key.casefold() == name.casefold()), default)


def _validate_level(width: int, height: int, entities: list[dict[str, Any]], mechanics: dict[str, Any]) -> None:
    if not entities:
        raise ValueError("Добавьте Player и Exit на карту.")

    positions: dict[tuple[int, int], list[str]] = {}
    ids: set[int] = set()
    counts = {"Player": 0, "Exit": 0, "Wall": 0, "Item": 0}
    for index, entity in enumerate(entities, start=1):
        if not isinstance(entity, dict):
            raise ValueError(f"Сущность {index} должна быть JSON-объектом.")
        entity_type = _get_ci(entity, "Type")
        if not isinstance(entity_type, str) or entity_type.casefold() not in {name.casefold() for name in counts}:
            raise ValueError(f"Сущность {index}: допустимые типы — Player, Exit, Wall и Item.")
        entity_type = next(name for name in counts if name.casefold() == entity_type.casefold())
        counts[entity_type] += 1

        x, y = _get_ci(entity, "X"), _get_ci(entity, "Y")
        if type(x) is not int or type(y) is not int:
            raise ValueError(f"Сущность {index} ({entity_type}): координаты X и Y должны быть целыми числами.")
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"Сущность {index} ({entity_type}) находится за границами карты.")
        positions.setdefault((x, y), []).append(entity_type)

        entity_id = _get_ci(entity, "Id")
        if entity_id is not None and type(entity_id) is not int:
            raise ValueError(f"Сущность {index}: ID должен быть целым числом или отсутствовать.")
        if entity_id is not None and entity_id > 0:
            if entity_id in ids:
                raise ValueError(f"ID сущности {entity_id} используется больше одного раза.")
            ids.add(entity_id)

    if counts["Player"] != 1:
        raise ValueError("На карте должен быть ровно один Player.")
    if counts["Exit"] != 1:
        raise ValueError("На карте должен быть ровно один Exit.")

    for (x, y), kinds in positions.items():
        if "Wall" in kinds:
            for entity_type in ("Player", "Exit", "Item"):
                if entity_type in kinds:
                    raise ValueError(f"{entity_type} не может находиться на клетке Wall ({x}, {y}).")
        if len(kinds) > 1:
            raise ValueError(f"Клетка ({x}, {y}) занята несколькими сущностями.")

    collect_items = _get_ci(mechanics, "CollectItems", True)
    exit_requires_all_items = _get_ci(mechanics, "ExitRequiresAllItems", True)
    wall_collision = _get_ci(mechanics, "WallCollision", True)
    require_completion = _get_ci(mechanics, "RequireCompletion", True)
    for name, value in (
        ("CollectItems", collect_items),
        ("ExitRequiresAllItems", exit_requires_all_items),
        ("WallCollision", wall_collision),
        ("RequireCompletion", require_completion),
    ):
        if type(value) is not bool:
            raise ValueError(f"Механика {name} должна иметь логическое значение.")
    if exit_requires_all_items and counts["Item"] > 0 and not collect_items:
        raise ValueError("ExitRequiresAllItems включён, но CollectItems выключен: предметы нельзя собрать.")


class GameLevelUpdateDTO(BaseModel):
    width: int = Field(gt=0, strict=True)
    height: int = Field(gt=0, strict=True)

    entities: list[dict[str, Any]]
    mechanics: dict[str, Any]

    @model_validator(mode="after")
    def validate_level(self):
        _validate_level(self.width, self.height, self.entities, self.mechanics)
        return self

class GameLevelCreateDTO(BaseModel):
    task_id: int = Field(gt=0, strict=True)
    width: int = Field(gt=0, strict=True)
    height: int = Field(gt=0, strict=True)

    entities: list[dict[str, Any]]
    mechanics: dict[str, Any]

    @model_validator(mode="after")
    def validate_level(self):
        _validate_level(self.width, self.height, self.entities, self.mechanics)
        return self

class GameLevelResponseDTO(BaseModel):
    id: int
    task_id: int
    width: int
    height: int

    entities: list[dict[str, Any]]
    mechanics: dict[str, Any]
