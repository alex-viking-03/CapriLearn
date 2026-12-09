import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from DTOs.CodeDTOs.CodeExecutionContext import CodeExecutionContext
from DTOs.CodeDTOs.CodeSubmissionRequestDTO import CodeSubmissionRequestDTO
from DTOs.CodeDTOs.CodeSubmissionResponseDTO import CodeSubmissionResponseDTO

from Models.Course import Course
from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.TaskTestCase import TaskTestCase

from Exceptions.TaskNotFoundException import TaskNotFoundException

from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from .PythonCodeRunner import run_python_code


def execute_code(
    db: Session,
    request: CodeSubmissionRequestDTO
) -> CodeExecutionResult:

    statement = (
        select(LessonTask)
        .where(LessonTask.id == request.task_id)
    )

    task = db.scalar(statement)

    if task is None:
        raise TaskNotFoundException("Task not found")

    test_statement = (
        select(TaskTestCase)
        .where(TaskTestCase.task_id == task.id)
        .order_by(TaskTestCase.id)
    )

    test_cases = db.scalars(test_statement).all()

    if not test_cases:
        response = CodeSubmissionResponseDTO(
            is_correct=False,
            passed_tests=0,
            total_tests=0,
            message="Для этого задания не настроены тесты"
        )

        context = CodeExecutionContext(
            is_correct=False,
            passed_tests=0,
            total_tests=0,
            stdout="",
            stderr="",
            error_message="Тесты для задания не настроены",
            timed_out=False
        )

        return CodeExecutionResult(
            response=response,
            context=context
        )

    passed_tests = 0
    stdout_results = []
    stderr_results = []

    error_message = None
    timed_out = False

    for test_number, test_case in enumerate(test_cases, start=1):

        stdin_data = format_input_data(test_case.input_data)

        if not isinstance(test_case.expected_result, dict):
            error_message = (
                "Некорректный формат ожидаемого результата теста"
            )
            break

        expected_output = test_case.expected_result.get("output")

        if expected_output is None:
            error_message = (
                "В тесте отсутствует ожидаемый output"
            )
            break

        result = run_python_code(
            request.code,
            stdin_data=stdin_data,
            timeout_seconds=5
        )

        if not test_case.is_hidden:

            if result.stdout:
                stdout_results.append(
                    f"Тест {test_number}:\n{result.stdout}"
                )

            if result.stderr:
                stderr_results.append(
                    f"Тест {test_number}:\n{result.stderr}"
                )

        if result.timed_out:
            timed_out = True
            error_message = result.error or "Превышено время выполнения"
            break

        if result.error is not None or result.exit_code != 0:
            error_message = (
                result.error
                or result.stderr
                or "Программа завершилась с ошибкой"
            )
            break

        expected_output = str(expected_output).strip()
        actual_output = result.stdout.strip()

        if actual_output == expected_output:
            passed_tests += 1

    is_correct = (
        error_message is None
        and passed_tests == len(test_cases)
    )

    response = CodeSubmissionResponseDTO(
        is_correct=is_correct,
        passed_tests=passed_tests,
        total_tests=len(test_cases),
        message=(
            "Все тесты пройдены"
            if is_correct
            else "Не все тесты пройдены"
        )
    )

    context = CodeExecutionContext(
        is_correct=is_correct,
        passed_tests=passed_tests,
        total_tests=len(test_cases),
        stdout="\n".join(stdout_results),
        stderr="\n".join(stderr_results),
        error_message=error_message,
        timed_out=timed_out
    )

    return CodeExecutionResult(
        response=response,
        context=context
    )


def format_input_data(input_data) -> str:
    if isinstance(input_data, str):
        return input_data

    if isinstance(input_data, (dict, list)):
        return json.dumps(
            input_data,
            ensure_ascii=False
        )

    return str(input_data)
