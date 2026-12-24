import json
from pydantic import ValidationError

from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO
from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from Enums.Verdict import Verdict
from Prompts.CodeReviewSystemPrompt import CODE_REVIEW_SYSTEM_PROMPT
from Services.CapriAIService import request_capri_text


def create_uncertain_result(explanation: str) -> CodeReviewResultDTO:
    return CodeReviewResultDTO(
        verdict=Verdict.UNCERTAIN,
        explanation=explanation,
        violations=[],
    )


def review_student_code(
    code: str,
    task_context: CapriTaskContextDTO,
    execution_result: CodeExecutionResult | None,
    game_result: GameResultDTO | None = None,
    game_completion_required: bool = True,
) -> CodeReviewResultDTO:
    if game_result is None:
        if execution_result is None:
            return create_uncertain_result("Не получены достоверные данные выполнения")
        if execution_result.timed_out:
            return CodeReviewResultDTO(
                verdict=Verdict.FAIL,
                explanation=execution_result.error_message or "Выполнение программы превысило лимит времени",
                violations=[],
            )
        if execution_result.error_message or (
            execution_result.exit_code is not None and execution_result.exit_code != 0
        ):
            return CodeReviewResultDTO(
                verdict=Verdict.FAIL,
                explanation=execution_result.error_message
                or execution_result.stderr
                or f"Python завершился с кодом {execution_result.exit_code}",
                violations=[],
            )
        if execution_result.exit_code is None:
            return create_uncertain_result("Не удалось подтвердить успешное завершение Python")

    elif game_result.status == "ExecutionError" or game_result.error_message:
        return CodeReviewResultDTO(
            verdict=Verdict.FAIL,
            explanation=game_result.error_message or "PythonBridge сообщил об ошибке выполнения",
            violations=[],
        )

    elif game_result.status not in {"Playing", "Completed"}:
        return create_uncertain_result("Получен неизвестный статус выполнения")

    elif not game_result.is_success:
        return CodeReviewResultDTO(
            verdict=Verdict.FAIL,
            explanation="Игровой движок сообщил о неуспешном выполнении",
            violations=[],
        )

    elif game_completion_required and game_result.status != "Completed":
        return CodeReviewResultDTO(
            verdict=Verdict.FAIL,
            explanation="Игровой уровень не завершён",
            violations=[],
        )

    review_context = {
        "execution_result": (
            execution_result.model_dump(mode="json")
            if execution_result is not None
            else None
        ),
        "game_engine_result": (
            game_result.model_dump(mode="json") if game_result is not None else None
        ),
        "game_completion_required": game_completion_required,
    }

    response_text = request_capri_text(
        instructions=(
            f"{CODE_REVIEW_SYSTEM_PROMPT}\n\n"
            "Условие и контекст задачи:\n"
            f"{task_context.model_dump_json(indent=2, ensure_ascii=False)}\n\n"
            "Результаты выполнения:\n"
            f"{json.dumps(review_context, ensure_ascii=False, indent=2)}"
        ),
        user_input=code,
    )
    if not response_text:
        return create_uncertain_result("ИИ не вернул текст проверки")
    response_text = response_text[response_text.find("{"):response_text.rfind("}") + 1]

    try:
        return CodeReviewResultDTO.model_validate_json(response_text)
    except (json.JSONDecodeError, ValidationError):
        return create_uncertain_result("Не удалось корректно обработать результат проверки ИИ")
