from sqlalchemy import select
from sqlalchemy.orm import Session

from Models.Course import Course
from Models.LectureTask import LectureTask

from DTOs.TaskDTO import AddUpdateTaskDTO


def get_lecture_tasks(db: Session, lecture_id: int):
    statement = (
        select(LectureTask)
        .where(LectureTask.lecture_id == lecture_id)
        .order_by(LectureTask.order)
    )

    return db.scalars(statement).all()


def get_task(db: Session, task_id: int):
    task = db.get(LectureTask, task_id)

    if task is None:
        return None

    print(f"""
    {task.description}
    {task.title}
    {task.starter_code}
    {task.instructions}
    {task.order}
    """)

    return task


def add_task(
    db: Session,
    request: AddUpdateTaskDTO
):
    lecture = db.get(Course, request.lecture_id)

    if lecture is None:
        return None

    task = LectureTask(
        lecture_id=lecture.id,
        title=request.title,
        description=request.description,
        instructions=request.instructions,
        starter_code=request.starter_code,
        order=request.order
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
    task = db.get(LectureTask, task_id)

    if task is None:
        return None

    task.title = request.title
    task.description = request.description
    task.instructions = request.instructions
    task.starter_code = request.starter_code
    task.order = request.order

    try:
        db.commit()
        db.refresh(task)
    except Exception:
        db.rollback()
        raise

    return task


def delete_task(db: Session, task_id: int):
    task = db.get(LectureTask, task_id)

    if task is None:
        return None

    try:
        db.delete(task)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return task