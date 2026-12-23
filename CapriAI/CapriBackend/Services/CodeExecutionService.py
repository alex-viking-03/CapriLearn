from sqlalchemy import select
from sqlalchemy.orm import Session

from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeSubmissionRequestDTO import CodeSubmissionRequestDTO
from Exceptions.TaskNotFoundException import TaskNotFoundException
from Models.LessonTask import LessonTask
from Models.User import User
from Services.AuthorizationService import get_course_for_task, require_course_view
from Services.PythonCodeRunner import run_python_code


def execute_code(
    db: Session,
    request: CodeSubmissionRequestDTO,
    current_user: User,
) -> CodeExecutionResult:
    task = db.scalar(
        select(LessonTask).where(LessonTask.id == request.task_id)
    )
    if task is None:
        raise TaskNotFoundException("Task not found")
    require_course_view(current_user, get_course_for_task(db, task.id))

    result = run_python_code(request.code, timeout_seconds=5)
    return CodeExecutionResult(
        stdout=result.stdout,
        stderr=result.stderr,
        exit_code=result.exit_code,
        timed_out=result.timed_out,
        error_message=result.error,
    )
