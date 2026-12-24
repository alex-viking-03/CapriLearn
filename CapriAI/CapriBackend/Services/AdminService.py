import os
import secrets

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from Database import engine
from DTOs.ModelDTOs.UserDTO import RegisterDTO
from Enums.UserRole import UserRole, parse_user_role
from Models.User import User
from Security.PasswordHasher import hash_password
from Services.AuthService import get_user_by_email, get_user_by_username

_ADMIN_LOCK_NAME = "capri_admin_role_bootstrap"


def _acquire_admin_lock(db: Session):
    if db.bind is None or db.bind.dialect.name != "mysql":
        return None
    connection = engine.connect()
    try:
        acquired = connection.scalar(
            text("SELECT GET_LOCK(:lock_name, 10)"),
            {"lock_name": _ADMIN_LOCK_NAME},
        )
        if acquired == 1:
            return connection
    except Exception:
        connection.close()
        raise
    connection.close()
    return None


def _release_admin_lock(connection) -> None:
    try:
        connection.scalar(
            text("SELECT RELEASE_LOCK(:lock_name)"),
            {"lock_name": _ADMIN_LOCK_NAME},
        )
    finally:
        connection.close()


def admin_exists(db: Session):
    return db.scalar(select(User).where(User.role == UserRole.ADMIN))


def list_users(db: Session):
    return db.scalars(select(User).order_by(User.id)).all()


def get_admin_by_id(admin_id: int, db: Session):
    return db.scalar(
        select(User)
        .where(User.role == UserRole.ADMIN, User.id == admin_id)
    )


def create_first_admin(
    request: RegisterDTO,
    bootstrap_token: str,
    db: Session,
):
    expected_token = os.getenv("CAPRI_ADMIN_BOOTSTRAP_TOKEN")
    if not expected_token or len(expected_token.encode("utf-8")) < 32:
        return "bootstrap_not_configured"
    if not secrets.compare_digest(bootstrap_token, expected_token):
        return "invalid_bootstrap_token"
    lock_connection = _acquire_admin_lock(db)
    if lock_connection is None:
        return "bootstrap_lock_unavailable"

    try:
        if admin_exists(db) is not None:
            return "admin_exists"
        if get_user_by_email(request.email, db) is not None:
            return "email_exists"
        if get_user_by_username(request.username, db) is not None:
            return "username_exists"

        admin = User(
            username=request.username,
            email=request.email,
            password_hash=hash_password(request.password),
            role=UserRole.ADMIN,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        return admin
    except Exception:
        db.rollback()
        raise
    finally:
        _release_admin_lock(lock_connection)


def change_user_role(user_id: int, role: UserRole | str, admin_id: int, db: Session):
    try:
        role = parse_user_role(role)
    except ValueError:
        return "invalid_role"
    lock_connection = _acquire_admin_lock(db)
    if db.bind is not None and db.bind.dialect.name == "mysql" and lock_connection is None:
        return "role_lock_unavailable"

    try:
        admin = db.scalar(
            select(User)
            .where(User.role == UserRole.ADMIN, User.id == admin_id)
            .with_for_update()
        )
        if admin is None:
            return "admin_not_found"
        if not admin.is_active:
            return "forbidden"

        user = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if user is None:
            return "user_not_found"
        if user.id == admin.id:
            return "cannot_change_own_role"

        if user.role == UserRole.ADMIN and role != UserRole.ADMIN:
            active_admin_ids = db.scalars(
                select(User.id)
                .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
                .with_for_update()
            )
            if len(active_admin_ids.all()) <= 1:
                return "last_admin"

        user.role = role
        db.commit()
        db.refresh(user)
        return user
    except Exception:
        db.rollback()
        raise
    finally:
        if lock_connection is not None:
            _release_admin_lock(lock_connection)
