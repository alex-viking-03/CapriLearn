from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from Models.Course import Course
from Models.Lesson import Lesson
from Models.User import User
from Models.LessonProgress import LessonProgress

from DTOs.ModelDTOs.LessonDTO import AddUpdateLessonDTO


def get_course_lessons(db: Session, course_id: int):
    statement = (
        select(Lesson)
        .where(Lesson.course_id == course_id)
        .order_by(Lesson.order)
    )

    return db.scalars(statement).all()


def get_lesson_by_id(db: Session, lesson_id: int):
    lesson = db.get(Lesson, lesson_id)

    if lesson is None:
        return None

    return lesson


def add_lesson(
    db: Session,
    request: AddUpdateLessonDTO
):
    course = db.get(Course, request.course_id)

    if course is None:
        return None

    lesson = Lesson(
        course_id=course.id,
        title=request.title,
        description=request.description,
        order=request.order
    )

    try:
        db.add(lesson)
        db.commit()
        db.refresh(lesson)
    except Exception:
        db.rollback()
        raise

    return lesson


def update_lesson(
    db: Session,
    lesson_id: int,
    request: AddUpdateLessonDTO
):
    lesson = db.get(Lesson, lesson_id)

    if lesson is None:
        return None

    course = db.get(Course, request.course_id)

    if course is None:
        return None

    lesson.course_id = course.id
    lesson.title = request.title
    lesson.description = request.description
    lesson.order = request.order

    try:
        db.commit()
        db.refresh(lesson)
    except Exception:
        db.rollback()
        raise

    return lesson


def delete_lesson(db: Session, lesson_id: int):
    lesson = db.get(Lesson, lesson_id)

    if lesson is None:
        return None

    try:
        db.delete(lesson)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return lesson


def start_lesson(user_id: int,
               db: Session,
               lesson_id: int):
    lesson = db.get(Lesson, lesson_id)

    if lesson is None:
        return None

    user = db.get(User, user_id)

    if user is None:
        return None

    statement = (select(LessonProgress)
                 .where(LessonProgress.lesson_id == lesson.id,
                        LessonProgress.user_id == user.id))

    progress = db.scalar(statement)

    if progress is not None:
        return progress

    progress = LessonProgress(
        user_id = user.id,
        lesson_id = lesson.id,
        is_completed = False,
        started_at = datetime.now(timezone.utc)
    );

    try:
        db.add(progress)
        db.commit()
        db.refresh(progress)
    except Exception:
        db.rollback()
        raise

    return progress


def finish_lesson(user_id: int,
                lesson_id: int,
                db: Session):
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        return None

    user = db.get(User, user_id)
    if user is None:
        return None

    statement = (select(LessonProgress)
                 .where(LessonProgress.lesson_id == lesson.id,
                        LessonProgress.user_id == user.id))

    progress = db.scalar(statement)

    if progress is None:
        return None

    if progress.is_completed:
        return progress

    progress.is_completed = True
    progress.completed_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(progress)
    except Exception:
        db.rollback()
        raise

    return progress