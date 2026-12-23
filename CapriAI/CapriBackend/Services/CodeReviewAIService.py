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
