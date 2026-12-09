from fastapi import APIRouter, HTTPException, Depends

from Exceptions.TaskNotFoundException import TaskNotFoundException
from DTOs.CapriDTOs.CapriSettings import CapriSettings
from DTOs.CapriDTOs.CapriMessageDTO import CapriMessageRequestDTO, CapriMessageResponseDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult

from Services.CapriConversationService import process_capri_message

from sqlalchemy.orm import Session

from Database import get_db
router = APIRouter(
    prefix="/api/capri",
    tags=["Capri"])

capri_settings = CapriSettings()

@router.get("/health")
async def health():
    return {
        "status": "healthy"
    }

@router.post("/message", response_model=CapriMessageResponseDTO)
def ask_capri(request: CapriMessageRequestDTO,
              checkup_results: CodeExecutionResult,
              db: Session = Depends(get_db)):
    try:
        result = process_capri_message(request, checkup_results,db)
    except TaskNotFoundException:
        raise HTTPException(
            404,
            "Task not found")

    if result == "User not found":
        raise HTTPException(
            404,
            result)
    if result == "Task not found":
        raise HTTPException(
            404,
            result)
    if result == "Conversation not found":
        raise HTTPException(
            404,
            result)

    return CapriMessageResponseDTO(response=result)

@router.get("/state")
async def get_capri_state():
    return {
        "is_visible": capri_settings.is_visible,
        "animations_enabled": capri_settings.animations_enabled,
        "status": "online"
        }

@router.patch("/settings")
async def update_capri_settings(settings: CapriSettings):
    global capri_settings

    capri_settings = settings

    return {
        "message": "Settings updated",
        "settings": capri_settings
        }