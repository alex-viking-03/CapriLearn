from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user, get_optional_current_user
from DTOs.GameDTOs.GameLevelDTO import (
    GameLevelCreateDTO,
    GameLevelResponseDTO,
    GameLevelUpdateDTO,
)
from Exceptions.TaskNotFoundException import TaskNotFoundException
from Models.GameLevel import GameLevel
from Models.LessonTask import LessonTask
from Models.User import User
from Services.AuthorizationService import get_course_for_task, require_course_management, require_course_view
from Services.GameLevelService import (
    create_level,
    get_game_level_by_task_id,
    update_game_level,
)

router = APIRouter(prefix="/api/game-levels", tags=["Game Levels"])


@router.post("/", response_model=GameLevelResponseDTO)
def create_game_level_controller(
    request: GameLevelCreateDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(LessonTask, request.task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_course_management(current_user, get_course_for_task(db, task.id))
    try:
        return create_level(db, request)
    except TaskNotFoundException as ex:
        raise HTTPException(404, str(ex)) from ex
    except ValueError as ex:
        raise HTTPException(409, str(ex)) from ex


@router.get("/task/{task_id}", response_model=GameLevelResponseDTO)
def get_game_level_controller(
    task_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(LessonTask, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_course_view(current_user, get_course_for_task(db, task.id))
    level = get_game_level_by_task_id(db, task_id)
    if level is None:
        raise HTTPException(404, "Game level not found")
    return level


@router.put("/{game_level_id}", response_model=GameLevelResponseDTO)
def update_game_level_controller(
    game_level_id: int,
    game_level_dto: GameLevelUpdateDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    level = db.get(GameLevel, game_level_id)
    if level is None:
        raise HTTPException(404, "Game level not found")
    require_course_management(current_user, get_course_for_task(db, level.task_id))
    return update_game_level(db, game_level_id, game_level_dto)


@router.delete("/{game_level_id}")
def delete_game_level_controller(
    game_level_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    level = db.get(GameLevel, game_level_id)
    if level is None:
        raise HTTPException(404, "Game level not found")
    require_course_management(current_user, get_course_for_task(db, level.task_id))
    db.delete(level)
    db.commit()
    return {"message": "Game level was deleted successfully", "game_level_id": game_level_id}
