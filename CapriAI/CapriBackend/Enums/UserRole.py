from enum import Enum

class UserRole(str, Enum):
    ADMIN = "Admin"
    MODERATOR = "Moderator"
    STUDENT = "Student"