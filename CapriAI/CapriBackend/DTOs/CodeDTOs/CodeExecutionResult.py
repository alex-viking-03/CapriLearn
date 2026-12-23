from pydantic import BaseModel


class CodeExecutionResult(BaseModel):
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    timed_out: bool = False
    error_message: str | None = None
