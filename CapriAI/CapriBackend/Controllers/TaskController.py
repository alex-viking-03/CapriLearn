from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from DTOs.ModelDTOs.TaskDTO import TaskDTO, AddUpdateTaskDTO
from Database import get_db

from Services import LessonService, TaskService

router = APIRouter(
    prefix="/api/tasks",
    tags=["Lesson tasks"])

@router.get("/{lesson_id}/tasks", response_model = list[TaskDTO])
def get_lesson_tasks(lesson_id: int,
                     db: Session = Depends(get_db)):
    lesson = LessonService.get_lesson_by_id(db, lesson_id)

    if lesson is None:
        raise HTTPException(404, "Lesson not found")

    tasks = TaskService.get_lesson_tasks(db, lesson.id)

    return tasks

@router.get("/{task_id}", response_model=TaskDTO)
def get_task_by_id(task_id: int,
             db: Session = Depends(get_db)):
    task = TaskService.get_task(db, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")

    return TaskDTO.model_validate(task)

@router.post("/", response_model = TaskDTO)
def add_task_to_lesson(request: AddUpdateTaskDTO,
                       db: Session = Depends(get_db)):
    task = TaskService.add_task(
        db,
        request)

    if task is None:
        raise HTTPException(404, "Lesson not found")

    return TaskDTO.model_validate(task)

@router.put("/{task_id}/update", response_model = TaskDTO)
def update_task(
    task_id: int,
    request: AddUpdateTaskDTO,
    db: Session = Depends(get_db)):
    task = TaskService.update_task(db, task_id, request)

    if task == "Task not found":
        raise HTTPException(
            404,
            task)

    if task == "Lesson not found":
        raise HTTPException(
            404,
            task)

    return TaskDTO.model_validate(task)

@router.delete("/{task_id}/delete")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)):
    task = TaskService.delete_task(db, task_id)

    if task is None:
        raise HTTPException(404, "Task not found")
    
    return{
        "message": "Task was deleted successfully",
        "task_id": task_id}