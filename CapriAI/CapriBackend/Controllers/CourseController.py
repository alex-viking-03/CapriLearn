from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user, get_optional_current_user, require_roles
from DTOs.ModelDTOs.CourseDTO import AddUpdateCourseDTO, CourseDTO
from Enums.ProgrammingLanguages import ProgrammingLanguages
from Enums.UserRole import UserRole
from Models.User import User
from Services import CourseService
from Services.AuthorizationService import require_course_view

router = APIRouter(prefix="/api/courses", tags=["Courses"])


def _course_result(result):
    errors = {
        "not_found": (404, "Course not found"),
        "forbidden": (403, "You cannot modify this course"),
        "status_locked": (409, "This course status does not allow author changes"),
        "has_learning_history": (
            409,
            "Course has associated learning history and cannot be deleted; archive it instead",
        ),
        "invalid_transition": (409, "Invalid course status transition"),
        "self_moderation_forbidden": (403, "A moderator cannot review their own course"),
    }
    if isinstance(result, str) and result in errors:
        code, detail = errors[result]
        raise HTTPException(code, detail)
    return result


@router.get("", response_model=list[CourseDTO])
def get_courses(
    my_courses: bool = False,
    search: str | None = Query(default=None, max_length=150),
    language: ProgrammingLanguages | None = None,
    difficulty: int | None = Query(default=None, ge=1),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    if my_courses and current_user is None:
        raise HTTPException(401, "Authentication required")
    return CourseService.get_courses(
        db=db,
        user=current_user,
        my_courses=my_courses,
        search=search,
        language=language,
        difficulty=difficulty,
    )


@router.post("", response_model=CourseDTO)
@router.post("/add_course", response_model=CourseDTO, include_in_schema=False)
def add_course(
    request: AddUpdateCourseDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CourseDTO.model_validate(CourseService.add_course(db, current_user, request))


@router.get("/moderation/queue", response_model=list[CourseDTO])
def get_moderation_queue(
    _: User = Depends(require_roles(UserRole.MODERATOR, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return CourseService.get_courses_for_moderation(db)


@router.get("/me/progress")
def get_my_course_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CourseService.get_whole_user_progress(db, current_user.id)


@router.get("/{course_id}", response_model=CourseDTO)
def get_course(
    course_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    course = require_course_view(current_user, CourseService.get_course(db, course_id))
    return CourseDTO.model_validate(course)


@router.put("/{course_id}/update", response_model=CourseDTO)
def update_course(
    course_id: int,
    request: AddUpdateCourseDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    result = _course_result(CourseService.update_course(db, course, current_user, request))
    return CourseDTO.model_validate(result)


@router.delete("/{course_id}/delete")
def delete_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    _course_result(CourseService.delete_course(db, course, current_user))
    return {"message": "Course was deleted successfully", "course_id": course_id}


@router.post("/{course_id}/submit-for-review", response_model=CourseDTO)
def submit_course_for_review(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    result = _course_result(CourseService.submit_course_for_review(db, course, current_user))
    return CourseDTO.model_validate(result)


@router.post("/{course_id}/moderation/approve", response_model=CourseDTO)
def approve_course(
    course_id: int,
    reviewer: User = Depends(require_roles(UserRole.MODERATOR, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    result = _course_result(CourseService.review_course(db, course, reviewer, approve=True))
    return CourseDTO.model_validate(result)


@router.post("/{course_id}/moderation/reject", response_model=CourseDTO)
def reject_course(
    course_id: int,
    reviewer: User = Depends(require_roles(UserRole.MODERATOR, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    result = _course_result(CourseService.review_course(db, course, reviewer, approve=False))
    return CourseDTO.model_validate(result)


@router.post("/{course_id}/reset-to-draft", response_model=CourseDTO)
def reset_rejected_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    result = _course_result(CourseService.reset_rejected_course(db, course, current_user))
    return CourseDTO.model_validate(result)


@router.post("/{course_id}/archive", response_model=CourseDTO)
def archive_course(
    course_id: int,
    _: User = Depends(require_roles(UserRole.MODERATOR, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    course = CourseService.get_course(db, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    result = _course_result(CourseService.archive_course(db, course))
    return CourseDTO.model_validate(result)


@router.get("/{course_id}/progress")
def get_course_progress(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = require_course_view(current_user, CourseService.get_course(db, course_id))
    progress = CourseService.get_course_progress(db, course.id, current_user.id)
    if isinstance(progress, str):
        raise HTTPException(404, progress)
    return progress
