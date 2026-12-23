from pydantic import ConfigDict, BaseModel
from datetime import datetime
from pydantic import Field

from Enums.UserRole import UserRole

class RegisterDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    email: str
    password: str

class LogInDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str
    password: str

class UserDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime

class AuthResponseDTO(UserDTO):
    access_token: str
    token_type: str = "bearer"

class ChangeUserRoleDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: UserRole


class AdminBootstrapDTO(RegisterDTO):
    bootstrap_token: str = Field(min_length=32, max_length=512)
