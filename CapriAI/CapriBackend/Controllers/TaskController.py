from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from DTOs.TaskDTO import TaskDTO, AddUpdateTaskDTO
from Database import get_db

from Services import LectureService, TaskService

router = APIRouter(
    prefix="/api/tasks",
    tags=["Lecture tasks"])

@router.get("/{lecture_id}/tasks", response_model = list[TaskDTO])
def get_lecture_tasks(lecture_id: int,
                     db: Session = Depends(get_db)):
    lecture = LectureService.get_lecture_by_id(db, lecture_id)

    if lecture is None:
        raise HTTPException(404, "Lecture not found")

    tasks = TaskService.get_lecture_tasks(db, lecture.id)

    return tasks

@router.get("/{task_id}", response_model=TaskDTO)
def get_task_by_id(task_id: int,
             db: Session = Depends(get_db)):
    task = TaskService.get_task(db, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")

    return TaskDTO.model_validate(task)

@router.post("/", response_model = TaskDTO)
def add_task_to_lecture(lecture_id: int,
                       request: AddUpdateTaskDTO,
                       db: Session = Depends(get_db)):
    task = TaskService.add_task(
        db,
        request)

    if task is None:
        raise HTTPException(404, "Course not found")

    return TaskDTO.model_validate(task)

@router.put("/{task_id}/update", response_model = TaskDTO)
def update_task(
    task_id: int,
    request: AddUpdateTaskDTO,
    db: Session = Depends(get_db)):
    task = TaskService.update_task(db, task_id, request)

    if task is None:
        raise HTTPException(
            404,
            "Task not found")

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