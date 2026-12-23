from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user
from DTOs.ModelDTOs.UserDTO import UserDTO
from Models.User import User
from Services.CourseService import get_courses, get_whole_user_progress

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserDTO)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
) -> UserDTO:
    return UserDTO.model_validate(current_user)


@router.get("/me/courses")
def get_my_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_courses(db=db, user_id=current_user.id, my_courses=True)


@router.get("/me/progress")
def get_my_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_whole_user_progress(db, current_user.id)
