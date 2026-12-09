from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from DTOs.ModelDTOs.LectureDTO import LectureDTO
from DTOs.ModelDTOs.LectureDTO import AddUpdateLectureDTO

from Services import LectureService

from Database import get_db

router = APIRouter(
    prefix="/api/lecture",
    tags=["Lecture"])

@router.get("/{lesson_id}/lesson_lecture", response_model=list[LectureDTO])
def get_lectures(lesson_id: int,
                 db: Session = Depends(get_db)):
    lectures = LectureService.get_lesson_lectures(lesson_id, db)

    return lectures

@router.get("/{lecture_id}", response_model=LectureDTO)
def get_lecture_by_id(lecture_id: int,
                      db: Session = Depends(get_db)):
    lecture = LectureService.get_lecture_by_id(lecture_id=lecture_id, db=db)

    if lecture is None:
        raise HTTPException(404, "Lecture not found")

    return lecture

@router.post('/', response_model=LectureDTO)
def add_lecture(request: AddUpdateLectureDTO,
                db: Session = Depends(get_db)):
    lecture = LectureService.add_lecture(request, db)

    if lecture is None:
        raise HTTPException(
            404,
            "Lesson not found")

    return LectureDTO.model_validate(lecture)

@router.put("/{lecture_id}", response_model=LectureDTO)
def update_lecture(lecture_id: int,
                   request: AddUpdateLectureDTO,
                   db: Session = Depends(get_db)):
    lecture = LectureService.update_lecture(lecture_id, request, db)

    if lecture == "Lecture not found":
        raise HTTPException(404, lecture)

    if lecture == "Task not found":
        raise HTTPException(404, lecture)

    return lecture

@router.delete("/{lecture_id}", response_model=LectureDTO)
def delete_lecture(lecture_id: int,
                   db: Session = Depends(get_db)):
    lecture = LectureService.delete_lecture(lecture_id, db)

    if lecture is None:
        raise HTTPException(404, "Lecture not found")

    return lecture