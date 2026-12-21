from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from Exceptions.GameLevelNotFoundException import GameLevelNotFoundException
from Database import get_db
from Services.GameLevelService import (
    create_level,
    get_game_level_by_task_id,
    update_game_level
)
from DTOs.GameDTOs.GameLevelDTO import GameLevelCreateDTO, GameLevelUpdateDTO, GameLevelResponseDTO

from Exceptions.TaskNotFoundException import TaskNotFoundException

router = APIRouter(
    prefix="/api/game-levels",
    tags=["Game Levels"]
)


@router.post("/", response_model=GameLevelResponseDTO)
def create_game_level_controller(
    request: GameLevelCreateDTO,
    db: Session = Depends(get_db)
):
    try:
        game_level = create_level(db, request)

        return game_level

    except TaskNotFoundException as ex:
        raise HTTPException(
            404,
            str(ex))

    except ValueError as ex:
        raise HTTPException(
            409,
            str(ex)
        )


@router.get("/task/{task_id}", response_model=GameLevelResponseDTO)
def get_game_level_controller(
    task_id: int,
    db: Session = Depends(get_db)
):
    try:
        game_level = get_game_level_by_task_id(db, task_id)
        return game_level
    except GameLevelNotFoundException as ex:
        raise HTTPException(
            404,
            str(ex)
        )




@router.put("/{game_level_id}", response_model=GameLevelResponseDTO)
def update_game_level_controller(
    game_level_id: int,
    game_level_dto: GameLevelUpdateDTO,
    db: Session = Depends(get_db)
):
    try:
        game_level = update_game_level(
            db,
            game_level_id,
            game_level_dto
        )

        return game_level
    
    except GameLevelNotFoundException as ex:
        raise HTTPException(
            404,
            str(ex)
        )
