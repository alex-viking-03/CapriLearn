from threading import Lock

from sqlalchemy.orm import Session
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from Models.User import User
from DTOs.ModelDTOs.UserDTO import LogInDTO, RegisterDTO
from Enums.UserRole import UserRole
from Database import engine
from Security.PasswordHasher import hash_password, verify_password

_ADMIN_LOCK_NAME = "capri_admin_role_bootstrap"
_registration_lock = Lock()

def get_user_by_email(email: str, db: Session):
    statement = (select(User).
                 where(User.email == email))

    return db.scalar(statement)

def get_user_by_username(username: str, db: Session):
    statement = (select(User).
                 where(User.username == username))

    return db.scalar(statement)

def register_user(request: RegisterDTO, db: Session):
    # MySQL advisory lock serializes this empty-table check across Backend workers.
    # The process lock also gives deterministic serialization for SQLite-based tests.
    _registration_lock.acquire()
    lock_connection = None
    try:
        if db.bind is not None and db.bind.dialect.name == "mysql":
            lock_connection = engine.connect()
            acquired = lock_connection.scalar(
                text("SELECT GET_LOCK(:lock_name, 10)"),
                {"lock_name": _ADMIN_LOCK_NAME},
            )
            if acquired != 1:
                lock_connection.close()
                lock_connection = None
                return "registration_lock_unavailable"

        if get_user_by_email(request.email, db) is not None:
            return "email_exists"
        if get_user_by_username(request.username, db) is not None:
            return "username_exists"

        # The lock is held from the empty-database check through commit.
        role = UserRole.ADMIN if db.scalar(select(User.id).limit(1)) is None else UserRole.STUDENT
        user = User(
            username=request.username,
            email=request.email,
            password_hash=hash_password(request.password),
            role=role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        if get_user_by_email(request.email, db) is not None:
            return "email_exists"
        if get_user_by_username(request.username, db) is not None:
            return "username_exists"
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        try:
            if lock_connection is not None:
                try:
                    lock_connection.scalar(
                        text("SELECT RELEASE_LOCK(:lock_name)"),
                        {"lock_name": _ADMIN_LOCK_NAME},
                    )
                finally:
                    lock_connection.close()
        finally:
            _registration_lock.release()

def login_user(request: LogInDTO, db: Session):
    statement = (select(User)
                 .where(User.email == request.email))
    
    user = db.scalar(statement)

    if user is None:
        return None
    elif not user.is_active:
        return None

    password_is_correct = verify_password(request.password, user.password_hash)

    if not password_is_correct:
        return None

    return user
