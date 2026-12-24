from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import require_roles
from DTOs.ModelDTOs.UserDTO import (
    AdminBootstrapDTO,
    ChangeUserRoleDTO,
    UserDTO,
)
from Enums.UserRole import UserRole
from Models.User import User
from Services.AdminService import (
    change_user_role as change_user_role_service,
    create_first_admin,
    list_users as list_users_service,
)

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserDTO])
def list_users(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return list_users_service(db)


@router.post("/setup", response_model=UserDTO)
def setup_admin(
    request: AdminBootstrapDTO,
    db: Session = Depends(get_db),
):
    admin = create_first_admin(request, request.bootstrap_token, db)
    if admin == "bootstrap_not_configured":
        raise HTTPException(503, "Admin bootstrap is not configured")
    if admin == "invalid_bootstrap_token":
        raise HTTPException(403, "Invalid admin bootstrap token")
    if admin == "bootstrap_lock_unavailable":
        raise HTTPException(503, "Admin bootstrap lock is unavailable")
    if admin == "username_exists":
        raise HTTPException(409, "Such username already exists")
    if admin == "email_exists":
        raise HTTPException(409, "Such email already exists")
    if admin == "admin_exists":
        raise HTTPException(409, "An administrator already exists")
    return UserDTO.model_validate(admin)


@router.put("/users/{user_id}/role", response_model=UserDTO)
def change_user_role(
    user_id: int,
    role: ChangeUserRoleDTO,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    user = change_user_role_service(user_id, role.role, admin.id, db)
    errors = {
        "admin_not_found": (404, "Admin not found"),
        "forbidden": (403, "Admin is deactivated"),
        "invalid_role": (400, "Invalid role"),
        "user_not_found": (404, "User not found"),
        "cannot_change_own_role": (400, "Cannot change own role"),
        "last_admin": (409, "Cannot remove the last active admin"),
        "role_lock_unavailable": (503, "Admin role lock is unavailable"),
    }
    if isinstance(user, str) and user in errors:
        code, detail = errors[user]
        raise HTTPException(code, detail)
    if not isinstance(user, User):
        raise HTTPException(400, "Unknown error")
    return UserDTO.model_validate(user)
