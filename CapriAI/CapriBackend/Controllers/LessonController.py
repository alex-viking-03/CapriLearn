from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user, get_optional_current_user
from DTOs.ModelDTOs.LessonDTO import AddUpdateLessonDTO, LessonDTO
from Models.Lesson import Lesson
from Models.User import User
from Services import LessonService
from Services.AuthorizationService import (
    get_course_for_lesson,
    require_course_management,
    require_course_view,
)
from Services.CourseService import get_course

router = APIRouter(prefix="/api/lessons", tags=["Course lessons"])


@router.get("/course/{course_id}", response_model=list[LessonDTO])
def get_course_lessons(
    course_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    course = require_course_view(current_user, get_course(db, course_id))
    return LessonService.get_course_lessons(db, course.id)


@router.get("/{lesson_id}", response_model=LessonDTO)
def get_lesson_by_id(
    lesson_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lesson = LessonService.get_lesson_by_id(db, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    require_course_view(current_user, get_course_for_lesson(db, lesson.id))
    return LessonDTO.model_validate(lesson)


@router.post("/", response_model=LessonDTO)
def add_lesson(
    request: AddUpdateLessonDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = require_course_management(current_user, get_course(db, request.course_id))
    return LessonDTO.model_validate(LessonService.add_lesson(db, request, course=course))


@router.put("/{lesson_id}/update", response_model=LessonDTO)
def update_lesson(
    lesson_id: int,
    request: AddUpdateLessonDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lesson = LessonService.get_lesson_by_id(db, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    require_course_management(current_user, get_course_for_lesson(db, lesson.id))
    target = require_course_management(current_user, get_course(db, request.course_id))
    return LessonDTO.model_validate(LessonService.update_lesson(db, lesson, request, target))


@router.delete("/{lesson_id}/delete")
def delete_lesson(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lesson = LessonService.get_lesson_by_id(db, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    require_course_management(current_user, get_course_for_lesson(db, lesson.id))
    result = LessonService.delete_lesson(db, lesson)
    if result == "has_learning_history":
        raise HTTPException(409, "Lesson has learning history and cannot be deleted")
    if result is None:
        raise HTTPException(404, "Lesson not found")
    return {"message": "Lesson was deleted successfully", "lesson_id": lesson_id}
