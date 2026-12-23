from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user, get_optional_current_user
from DTOs.ModelDTOs.TaskDTO import AddUpdateTaskDTO, TaskDTO
from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.User import User
from Services import TaskService
from Services.AuthorizationService import (
    get_course_for_task,
    require_course_management,
    require_course_view,
)
from Services.CourseService import get_course
from Services.LessonService import get_lesson_by_id

router = APIRouter(prefix="/api/tasks", tags=["Lesson tasks"])


def _require_target_lesson(db: Session, lesson_id: int, user: User) -> Lesson:
    lesson = get_lesson_by_id(db, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    course = require_course_view(user, get_course(db, lesson.course_id))
    require_course_management(user, course)
    return lesson


@router.get("/{lesson_id}/tasks", response_model=list[TaskDTO])
def get_lesson_tasks(
    lesson_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    lesson = get_lesson_by_id(db, lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    require_course_view(current_user, get_course(db, lesson.course_id))
    return TaskService.get_lesson_tasks(db, lesson.id)


@router.get("/{task_id}", response_model=TaskDTO)
def get_task_by_id(
    task_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    course = get_course_for_task(db, task_id)
    if course is None:
        raise HTTPException(404, "Task not found")
    require_course_view(current_user, course)
    task = TaskService.get_task(db, task_id)
    return TaskDTO.model_validate(task)


@router.post("/", response_model=TaskDTO)
def add_task_to_lesson(
    request: AddUpdateTaskDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_target_lesson(db, request.lesson_id, current_user)
    task = TaskService.add_task(db, request)
    return TaskDTO.model_validate(task)


@router.put("/{task_id}/update", response_model=TaskDTO)
def update_task(
    task_id: int,
    request: AddUpdateTaskDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(LessonTask, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_course_management(current_user, get_course_for_task(db, task.id))
    _require_target_lesson(db, request.lesson_id, current_user)
    updated = TaskService.update_task(db, task_id, request)
    return TaskDTO.model_validate(updated)


@router.delete("/{task_id}/delete")
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(LessonTask, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_course_management(current_user, get_course_for_task(db, task.id))
    result = TaskService.delete_task(db, task_id)
    if result == "has_learning_history":
        raise HTTPException(409, "Task has AI history and cannot be deleted")
    if result is None:
        raise HTTPException(404, "Task not found")
    return {"message": "Task was deleted successfully", "task_id": task_id}
