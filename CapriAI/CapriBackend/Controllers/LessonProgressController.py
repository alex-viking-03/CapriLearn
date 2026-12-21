
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from Database import get_db
from Services.LessonProgressService import (
    start_lesson,
    complete_lesson
)
from DTOs.ModelDTOs.LessonProgressDTO import LessonProgressDTO


router = APIRouter(
    prefix="/api/lesson-progress",
    tags=["Lesson Progress"]
)


@router.post(
    "/{user_id}/{lesson_id}/start",
    response_model=LessonProgressDTO
)
def start_lesson_endpoint(
    user_id: int,
    lesson_id: int,
    db: Session = Depends(get_db)
):
    return start_lesson(user_id, lesson_id, db)


@router.post(
    "/{user_id}/{lesson_id}/complete",
    response_model=LessonProgressDTO
)
def complete_lesson_endpoint(
    user_id: int,
    lesson_id: int,
    db: Session = Depends(get_db)
):
    return complete_lesson(user_id, lesson_id, db)
