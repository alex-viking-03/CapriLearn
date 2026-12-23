from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user
from DTOs.ModelDTOs.LessonProgressDTO import LessonProgressDTO
from Models.Lesson import Lesson
from Models.User import User
from Services.AuthorizationService import get_course_for_lesson, require_course_view
from Services.LessonProgressService import complete_lesson, get_lesson_progress, start_lesson

router = APIRouter(prefix="/api/lesson-progress", tags=["Lesson Progress"])


def _require_available_lesson(db: Session, lesson_id: int, user: User) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    require_course_view(user, get_course_for_lesson(db, lesson.id))
    return lesson


@router.post("/{lesson_id}/start", response_model=LessonProgressDTO)
def start_lesson_endpoint(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_available_lesson(db, lesson_id, current_user)
    return start_lesson(current_user.id, lesson_id, db)


@router.get("/{lesson_id}", response_model=LessonProgressDTO | None)
def get_lesson_progress_endpoint(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_available_lesson(db, lesson_id, current_user)
    return get_lesson_progress(current_user.id, lesson_id, db)


@router.post("/{lesson_id}/complete", response_model=LessonProgressDTO)
def complete_lesson_endpoint(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_available_lesson(db, lesson_id, current_user)
    return complete_lesson(current_user.id, lesson_id, db)
