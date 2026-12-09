from dataclasses import dataclass


@dataclass
class CodeExecutionContext:
    is_correct: bool
    passed_tests: int
    total_tests: int

    stdout: str
    stderr: str

    error_message: str | None
    timed_out: bool