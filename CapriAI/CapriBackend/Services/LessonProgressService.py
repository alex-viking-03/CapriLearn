
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from Models.LessonProgress import LessonProgress


def get_lesson_progress(user_id: int, lesson_id: int, db: Session) -> LessonProgress | None:
    statement = select(LessonProgress).where(
        LessonProgress.user_id == user_id,
        LessonProgress.lesson_id == lesson_id,
    )
    return db.scalar(statement)


def get_or_create_progress(
    user_id: int,
    lesson_id: int,
    db: Session
) -> LessonProgress:

    statement = select(LessonProgress).where(
        LessonProgress.user_id == user_id,
        LessonProgress.lesson_id == lesson_id
    )

    progress = db.execute(statement).scalar()

    if progress is None:
        progress = LessonProgress(
            user_id=user_id,
            lesson_id=lesson_id
        )

        try:
            db.add(progress)
            db.commit()
            db.refresh(progress)
        except Exception:
            db.rollback()
            raise

    return progress


def start_lesson(
    user_id: int,
    lesson_id: int,
    db: Session
) -> LessonProgress:

    progress = get_or_create_progress(user_id, lesson_id, db)

    return progress


def complete_lesson(
    user_id: int,
    lesson_id: int,
    db: Session
) -> LessonProgress:

    progress = get_or_create_progress(user_id, lesson_id, db)

    if progress.is_completed:
        return progress

    now = datetime.now(timezone.utc)

    progress.is_completed = True
    progress.completed_at = now

    try:
        db.commit()
        db.refresh(progress)
    except Exception:
        db.rollback()
        raise

    return progress
