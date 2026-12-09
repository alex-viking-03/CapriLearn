from sqlalchemy import select
from sqlalchemy.orm import Session

from Models.Course import Course
from DTOs.ModelDTOs.LectureDTO import AddUpdateLectureDTO

from Models.Lesson import Lesson
from Models.Lecture import Lecture


def get_lesson_lectures(lesson_id: int,
                      db: Session):
    statement = (select(Lecture).
                 where(Lecture.lesson_id == lesson_id)
                 .order_by(Lecture.order))

    return db.scalars(statement).all()


def get_lecture_by_id(lecture_id: int,
                      db: Session):
    statement = (select(Lecture)
                 .where(Lecture.id == lecture_id))

    return db.scalar(statement)


def add_lecture(request: AddUpdateLectureDTO, db: Session):
    lesson = db.get(Lesson, request.lesson_id)

    if lesson is None:
        return None

    lecture = Lecture(
        lesson_id=lesson.id,
        title=request.title,
        explanation=request.explanation,
        code_example=request.code_example,
        order=request.order
        )

    try:
        db.add(lecture)
        db.commit()
        db.refresh(lecture)
    except Exception:
        db.rollback()
        raise
    
    return lecture


def update_lecture(lecture_id: int, request: AddUpdateLectureDTO, db: Session):
    lecture = db.get(Lecture, lecture_id)
    if lecture is None:
        return "Lecture not found"

    lesson = db.get(Lesson, request.lesson_id)
    if lesson is None:
        return "Lesson not found"

    lecture.lesson_id = lesson.id
    lecture.title = request.title
    lecture.explanation = request.explanation
    lecture.code_example = request.code_example
    lecture.order = request.order
    
    try:
        db.commit()
        db.refresh(lecture)
    except Exception:
        db.rollback()
        raise

    return lecture


def delete_lecture(lecture_id: int, db: Session):
    lecture = db.get(Lecture, lecture_id)

    if lecture is None:
        return None

    try:
        db.delete(lecture)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return lecture