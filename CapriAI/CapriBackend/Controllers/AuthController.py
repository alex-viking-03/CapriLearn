from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from DTOs.ModelDTOs.UserDTO import AuthResponseDTO, UserDTO, RegisterDTO, LogInDTO
from Database import get_db
from Services.AuthService import register_user, login_user
from Security.TokenService import create_access_token
router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"])

@router.post("/register", response_model=AuthResponseDTO)
def register(request: RegisterDTO,
             db: Session = Depends(get_db)):
    user = register_user(request, db)

    if user == "email_exists":
        raise HTTPException(409, "User with such email is already exists")
    elif user == "username_exists":
        raise HTTPException(409, "User with such username is already exists")
    elif user == "registration_lock_unavailable":
        raise HTTPException(503, "Registration is temporarily unavailable")

    user_dto = UserDTO.model_validate(user)
    return AuthResponseDTO(
        **user_dto.model_dump(),
        access_token=create_access_token(user.id),
    )

@router.post("/login", response_model=AuthResponseDTO)
def login(request: LogInDTO,
          db: Session = Depends(get_db)):
    user = login_user(request, db)

    if user is None:
        raise HTTPException(401, "Invalid email or password")

    user_dto = UserDTO.model_validate(user)
    return AuthResponseDTO(
        **user_dto.model_dump(),
        access_token=create_access_token(user.id),
    )
