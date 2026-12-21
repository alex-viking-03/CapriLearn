from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from DTOs.ModelDTOs.LessonDTO import LessonDTO, AddUpdateLessonDTO
from Database import get_db

from Services import CourseService, LessonService


router = APIRouter(
    prefix="/api/lessons",
    tags=["Course lessons"]
)


@router.get("/course/{course_id}", response_model=list[LessonDTO])
def get_course_lessons(course_id: int,  
                       db: Session = Depends(get_db)):
    course = CourseService.get_course(db, course_id)

    if course is None:
        raise HTTPException(404, "Course not found")

    lessons = LessonService.get_course_lessons(
        db,
        course.id
    )

    return lessons


@router.get("/{lesson_id}", response_model=LessonDTO)
def get_lesson_by_id(lesson_id: int, 
                     db: Session = Depends(get_db)):
    lesson = LessonService.get_lesson_by_id(db, lesson_id)

    if lesson is None:
        raise HTTPException(404, "Lesson not found")

    return LessonDTO.model_validate(lesson)


@router.post("/", response_model=LessonDTO)
def add_lesson(request: AddUpdateLessonDTO, db: Session = Depends(get_db)):
    lesson = LessonService.add_lesson(
        db,
        request
    )

    if lesson is None:
        raise HTTPException(404, "Course not found")

    return LessonDTO.model_validate(lesson)


@router.put("/{lesson_id}/update", response_model=LessonDTO)
def update_lesson(
    lesson_id: int,
    request: AddUpdateLessonDTO,
    db: Session = Depends(get_db)
):
    lesson = LessonService.update_lesson(
        db,
        lesson_id,
        request
    )

    if lesson is None:
        raise HTTPException(
            404,
            "Lesson or course not found"
        )

    return LessonDTO.model_validate(lesson)


@router.delete("/{lesson_id}/delete")
def delete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db)
):
    lesson = LessonService.delete_lesson(
        db,
        lesson_id
    )

    if lesson is None:
        raise HTTPException(404, "Lesson not found")

    return {
        "message": "Lesson was deleted successfully",
        "lesson_id": lesson_id
    }