from fastapi import APIRouter, HTTPException, Depends

from Exceptions.TaskNotFoundException import TaskNotFoundException
from Exceptions.UserNotFoundException import UserNotFoundException
from Exceptions.ConversationNotFoundException import ConversationNotFoundException

from Services.CapriConversationService import process_capri_message

from DTOs.CapriDTOs.CapriSettings import CapriSettings
from DTOs.CapriDTOs.CapriMessageDTO import CapriMessageRequestDTO, CapriMessageResponseDTO
from DTOs.CapriDTOs.CapriSubmissionDTO import CapriSubmissionDTO

from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user, require_roles
from Enums.UserRole import UserRole
from Models.User import User
router = APIRouter(
    prefix="/api/capri",
    tags=["Capri"])

capri_settings = CapriSettings()

@router.get("/health")
async def health():
    return {
        "status": "healthy"
    }

@router.post("/submit", response_model=CapriMessageResponseDTO)
def check_code_with_capri(request: CapriSubmissionDTO,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    try:
        result = process_capri_message(request, db, current_user)
    
    except TaskNotFoundException:
        raise HTTPException(
            404,
            "Task not found"
            )
    
    except ConversationNotFoundException:
        raise HTTPException(
            404,
            "Conversation not found"
            )

    except UserNotFoundException:
        raise HTTPException(
            404,
            "User not found"
            )

    except TypeError as ex:
        raise HTTPException(
            400,
            str(ex))

    return result

@router.post("/message", response_model=CapriMessageResponseDTO)
def ask_capri(request: CapriMessageRequestDTO,
              current_user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    try:
        result = process_capri_message(request, db, current_user)
    
    except UserNotFoundException:
        raise HTTPException(
            404,
            "User not found"
            )

    except ConversationNotFoundException:
        raise HTTPException(
            404,
            "Conversation not found"
            )
    
    except TypeError as ex:
        raise HTTPException(
            400,
            str(ex)
        )

    return result

@router.get("/state")
async def get_capri_state(_: User = Depends(get_current_user)):
    return {
        "is_visible": capri_settings.is_visible,
        "animations_enabled": capri_settings.animations_enabled,
        "status": "online"
        }

@router.patch("/settings")
async def update_capri_settings(
    settings: CapriSettings,
    _: User = Depends(require_roles(UserRole.ADMIN)),
):
    global capri_settings

    capri_settings = settings

    return {
        "message": "Settings updated",
        "settings": capri_settings
        }
