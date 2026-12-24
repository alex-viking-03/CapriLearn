from enum import Enum

class UserRole(str, Enum):
    ADMIN = "Admin"
    MODERATOR = "Moderator"
    STUDENT = "Student"


def parse_user_role(value: object) -> UserRole:
    if isinstance(value, UserRole):
        return value
    if isinstance(value, str):
        normalized = value.strip().casefold()
        for role in UserRole:
            if normalized in {role.name.casefold(), role.value.casefold()}:
                return role
    raise ValueError("Invalid user role")
