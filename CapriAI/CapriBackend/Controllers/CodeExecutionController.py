from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from Database import get_db
from Dependencies.Auth import get_current_user
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeSubmissionRequestDTO import CodeSubmissionRequestDTO
from Exceptions.TaskNotFoundException import TaskNotFoundException
from Models.User import User
from Services.CodeExecutionService import execute_code

router = APIRouter(prefix="/api/code", tags=["Code Execution"])


@router.post("/execute", response_model=CodeExecutionResult)
async def execute_code_controller(
    request: CodeSubmissionRequestDTO,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CodeExecutionResult:
    try:
        return execute_code(db, request, current_user)
    except TaskNotFoundException:
        raise HTTPException(status_code=404, detail="Task not found")
