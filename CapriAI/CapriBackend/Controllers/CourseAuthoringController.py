import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user
from DTOs.ModelDTOs.CourseAuthoringDTO import (
    CourseDraftResultDTO,
    CourseSubmissionRequestDTO,
    CourseSubmissionResponseDTO,
    GenerateCourseDraftRequestDTO,
    ReviseCourseDraftRequestDTO,
)
from Models.User import User
from Services.CourseAuthoringAIService import (
    CourseAuthoringAIError,
    generate_course_draft,
    revise_course_draft,
)
from Services.CourseAuthoringService import submit_generated_course

router = APIRouter(prefix="/api/courses/ai", tags=["AI Course Authoring"])
logger = logging.getLogger(__name__)


@router.post("/generate", response_model=CourseDraftResultDTO)
def generate_course_draft_controller(
    request: GenerateCourseDraftRequestDTO,
    _: User = Depends(get_current_user),
):
    try:
        return generate_course_draft(request)
    except CourseAuthoringAIError as ex:
        logger.error("Course generation failed: stage=%s http_status=%s", ex.stage, ex.http_status)
        detail = (
            "AI-провайдер временно недоступен. Попробуйте ещё раз позже."
            if ex.http_status == 503
            else "Capri не смог получить корректный черновик курса. Попробуйте ещё раз."
        )
        raise HTTPException(ex.http_status, detail) from ex


@router.post("/revise", response_model=CourseDraftResultDTO)
def revise_course_draft_controller(
    request: ReviseCourseDraftRequestDTO,
    _: User = Depends(get_current_user),
):
    try:
        return revise_course_draft(request)
    except CourseAuthoringAIError as ex:
        logger.error("Course revision failed: stage=%s http_status=%s", ex.stage, ex.http_status)
        detail = (
            "AI-провайдер временно недоступен. Попробуйте ещё раз позже."
            if ex.http_status == 503
            else "Capri не смог корректно изменить черновик. Попробуйте ещё раз."
        )
        raise HTTPException(ex.http_status, detail) from ex


@router.post("/submit", response_model=CourseSubmissionResponseDTO, status_code=201)
def submit_generated_course_controller(
    request: CourseSubmissionRequestDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return submit_generated_course(db, current_user, request.course)
    except PermissionError as ex:
        raise HTTPException(403, "The current user cannot submit a course") from ex
    except Exception as ex:
        raise HTTPException(500, "The course could not be submitted; no changes were saved") from ex
