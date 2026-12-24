from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from Models.Course import Course
from Models.Lesson import Lesson
from Models.User import User
from Models.LessonProgress import LessonProgress
from Models.AIConversation import AIConversation
from Models.LessonTask import LessonTask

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
    request: AddUpdateLessonDTO,
    course: Course,
):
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
    lesson: Lesson,
    request: AddUpdateLessonDTO,
    course: Course,
):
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


def delete_lesson(db: Session, lesson: Lesson):
    lesson = db.scalar(
        select(Lesson)
        .where(Lesson.id == lesson.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if lesson is None:
        return None
    db.scalars(
        select(LessonTask.id)
        .where(LessonTask.lesson_id == lesson.id)
        .with_for_update()
    ).all()
    has_progress = db.scalar(
        select(LessonProgress.id)
        .where(LessonProgress.lesson_id == lesson.id)
        .limit(1)
        .with_for_update()
    ) is not None
    has_ai_history = db.scalar(
        select(AIConversation.id)
        .join(LessonTask, AIConversation.task_id == LessonTask.id)
        .where(LessonTask.lesson_id == lesson.id)
        .limit(1)
        .with_for_update()
    ) is not None
    if has_progress or has_ai_history:
        return "has_learning_history"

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

def get_course_lessons_with_progress(
    db: Session,
    course_id: int,
    user_id: int
):
    lessons = get_course_lessons(db, course_id)

    if not lessons:
        return {
            "lessons": [],
            "next_lesson_id": None,
            "has_progress": False,
        }

    statement = select(LessonProgress).where(
        LessonProgress.user_id == user_id,
        LessonProgress.lesson_id.in_([lesson.id for lesson in lessons])
    )

    progress_records = db.scalars(statement).all()

    progress_map = {
        progress.lesson_id: progress.is_completed
        for progress in progress_records
    }

    next_lesson_id = next(
        (
            lesson.id
            for lesson in lessons
            if not progress_map.get(lesson.id, False)
        ),
        None
    )

    result = []

    for lesson in lessons:
        is_completed = progress_map.get(lesson.id, False)

        result.append({
            "id": lesson.id,
            "course_id": lesson.course_id,
            "title": lesson.title,
            "description": lesson.description,
            "order": lesson.order,
            "is_completed": is_completed,
            "is_next": lesson.id == next_lesson_id
        })

    return {
        "lessons": result,
        "next_lesson_id": next_lesson_id,
        "has_progress": bool(progress_records),
    }
