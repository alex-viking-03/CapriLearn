from sqlalchemy.orm import Session
from sqlalchemy import select

from Exceptions.TaskNotFoundException import TaskNotFoundException
from Exceptions.GameLevelNotFoundException import GameLevelNotFoundException

from DTOs.GameDTOs.GameLevelDTO import GameLevelCreateDTO, GameLevelUpdateDTO

from Models.GameLevel import GameLevel
from Models.LessonTask import LessonTask

def create_level(db: Session,
                 request: GameLevelCreateDTO):
    try:
        task = db.scalar(select(LessonTask)
                         .where(LessonTask.id == request.task_id))

        if task is None:
            raise TaskNotFoundException("Task not found")

        if task.game_level is not None:
            raise ValueError(
                "Для этого задания игровой уровень уже существует")

        game_level = GameLevel(
            task_id = task.id,
            width = request.width,
            height = request.height,
            entities = request.entities,
            mechanics = request.mechanics)

        db.add(game_level)
        db.commit()
        db.refresh(game_level)

        return game_level
    except:
        db.rollback()
        raise

def get_game_level_by_task_id(
    db: Session,
    task_id: int
):
    statement = select(GameLevel).where(
        GameLevel.task_id == task_id
    )

    return db.scalar(statement)


def update_game_level(
    db: Session,
    game_level_id: int,
    request: GameLevelUpdateDTO
):
    game_level = db.get(GameLevel, game_level_id)

    if game_level is None:
        raise GameLevelNotFoundException("Game level not found")

    try:
        game_level.width = request.width
        game_level.height = request.height
        game_level.entities = request.entities
        game_level.mechanics = request.mechanics

        db.commit()
        db.refresh(game_level)

        return game_level

    except Exception:
        db.rollback()
        raise