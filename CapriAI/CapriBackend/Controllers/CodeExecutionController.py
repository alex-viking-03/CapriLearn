from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from Exceptions.TaskNotFoundException import TaskNotFoundException

from Database import get_db
from DTOs.CodeDTOs.CodeSubmissionRequestDTO import CodeSubmissionRequestDTO
from DTOs.CodeDTOs.CodeSubmissionResponseDTO import CodeSubmissionResponseDTO
from Services.CodeExecutionService import execute_code

router = APIRouter(
    prefix="/api/code",
    tags=["Code Execution"])

@router.post("/execute")
async def execute_code_controller(
    request: CodeSubmissionRequestDTO,
    db: Session = Depends(get_db)):
    try:
        result = execute_code(db, request)
        return result
    except TaskNotFoundException:
        raise HTTPException(
            404,
            "Task not found")