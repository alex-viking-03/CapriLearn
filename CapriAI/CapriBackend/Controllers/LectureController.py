from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user, get_optional_current_user
from DTOs.ModelDTOs.LectureDTO import AddUpdateLectureDTO, LectureDTO
from Models.Lesson import Lesson
from Models.Lecture import Lecture
from Models.User import User
from Services import LectureService
from Services.AuthorizationService import (
    get_course_for_lecture,
    get_course_for_lesson,
    require_course_management,
    require_course_view,
)
from Services.CourseService import get_course

router = APIRouter(prefix="/api/lecture", tags=["Lecture"])


def _require_target_lesson(db: Session, lesson_id: int, current_user: User) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    require_course_management(
        current_user,
        require_course_view(current_user, get_course_for_lesson(db, lesson.id)),
    )
    return lesson


@router.get("/{lesson_id}/lesson_lecture", response_model=list[LectureDTO])
def get_lectures(
    lesson_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    require_course_view(current_user, get_course_for_lecture_by_lesson(db, lesson_id))
    return LectureService.get_lesson_lectures(lesson_id, db)


@router.get("/{lecture_id}", response_model=LectureDTO)
def get_lecture_by_id(
    lecture_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lecture = LectureService.get_lecture_by_id(lecture_id, db)
    if lecture is None:
        raise HTTPException(404, "Lecture not found")
    require_course_view(current_user, get_course_for_lecture(db, lecture.id))
    return LectureDTO.model_validate(lecture)


@router.post("/", response_model=LectureDTO)
def add_lecture(
    request: AddUpdateLectureDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_target_lesson(db, request.lesson_id, current_user)
    lecture = LectureService.add_lecture(request, db)
    return LectureDTO.model_validate(lecture)


@router.put("/{lecture_id}", response_model=LectureDTO)
def update_lecture(
    lecture_id: int,
    request: AddUpdateLectureDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lecture = LectureService.get_lecture_by_id(lecture_id, db)
    if lecture is None:
        raise HTTPException(404, "Lecture not found")
    require_course_management(current_user, get_course_for_lecture(db, lecture.id))
    _require_target_lesson(db, request.lesson_id, current_user)
    updated = LectureService.update_lecture(lecture_id, request, db)
    return LectureDTO.model_validate(updated)


@router.delete("/{lecture_id}")
def delete_lecture(
    lecture_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lecture = LectureService.get_lecture_by_id(lecture_id, db)
    if lecture is None:
        raise HTTPException(404, "Lecture not found")
    require_course_management(current_user, get_course_for_lecture(db, lecture.id))
    LectureService.delete_lecture(lecture_id, db)
    return {"message": "Lecture was deleted successfully", "lecture_id": lecture_id}


def get_course_for_lecture_by_lesson(db: Session, lesson_id: int):
    lesson = db.get(Lesson, lesson_id)
    return get_course(db, lesson.course_id) if lesson is not None else None
