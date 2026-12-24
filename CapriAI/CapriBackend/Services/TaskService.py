from sqlalchemy import select
from sqlalchemy.orm import Session

from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.AIConversation import AIConversation

from DTOs.ModelDTOs.TaskDTO import AddUpdateTaskDTO


def get_lesson_tasks(db: Session, lesson_id: int):
    statement = (
        select(LessonTask)
        .where(LessonTask.lesson_id == lesson_id)
        .order_by(LessonTask.order)
    )

    return db.scalars(statement).all()


def get_task(db: Session, task_id: int):
    return db.get(LessonTask, task_id)


def add_task(
    db: Session,
    request: AddUpdateTaskDTO
):
    lesson = db.get(Lesson, request.lesson_id)

    if lesson is None:
        return None

    task = LessonTask(
        lesson_id=lesson.id,
        title=request.title,
        description=request.description,
        instructions=request.instructions,
        starter_code=request.starter_code,
        order=request.order,
        game_level_is_required=request.game_level_is_required,
    )
    try:
        db.add(task)
        db.commit()
        db.refresh(task)
    except Exception:
        db.rollback()
        raise

    return task


def update_task(db: Session, task_id: int, request: AddUpdateTaskDTO):
    task = db.get(LessonTask, task_id)
    if task is None:
        return "Task not found"

    lesson = db.get(Lesson, request.lesson_id)
    if lesson is None:
        return "Lesson not found"

    task.lesson_id = request.lesson_id
    task.title = request.title
    task.description = request.description
    task.instructions = request.instructions
    task.starter_code = request.starter_code
    task.order = request.order
    task.game_level_is_required = request.game_level_is_required

    try:
        db.commit()
        db.refresh(task)
    except Exception:
        db.rollback()
        raise

    return task


def delete_task(db: Session, task_id: int):
    task = db.scalar(
        select(LessonTask)
        .where(LessonTask.id == task_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if task is None:
        return None

    has_ai_history = db.scalar(
        select(AIConversation.id)
        .where(AIConversation.task_id == task.id)
        .limit(1)
        .with_for_update()
    ) is not None
    if has_ai_history:
        return "has_learning_history"

    try:
        db.delete(task)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return task
