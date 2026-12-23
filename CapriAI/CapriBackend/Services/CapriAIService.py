import json

from openrouter import OpenRouter
from openrouter.utils.retries import BackoffStrategy, RetryConfig

from Config import OPENROUTER_KEY
from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO
from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from Prompts.CapriSystemPrompt import CAPRI_SYSTEM_PROMPT


class CapriAIRequestError(RuntimeError):
    """A provider request failed or returned no completed response."""


def request_capri_text(
    instructions: str,
    user_input: str,
    json_schema: dict | None = None,
    schema_name: str = "capri_response",
) -> str:
    if not OPENROUTER_KEY or not OPENROUTER_KEY.strip():
        raise CapriAIRequestError("AI provider is not configured")

    request_options = {
        "model": "openrouter/auto",
        "instructions": instructions,
        "input": user_input,
    }
    if json_schema is not None:
        request_options["text"] = {
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "schema": json_schema,
                "strict": False,
            }
        }

    try:
        with OpenRouter(
            api_key=OPENROUTER_KEY,
            timeout_ms=30_000,
            retry_config=RetryConfig(
                "none",
                BackoffStrategy(500, 1000, 1.5, 1000),
                retry_connection_errors=False,
            ),
        ) as client:
            response = client.responses.send(**request_options)
        if response.status != "completed":
            raise CapriAIRequestError("AI provider did not complete the request")

        message = next((item for item in response.output if item.type == "message"), None)
        if message is None:
            return ""
        return "\n".join(part.text for part in message.content if part.type == "output_text")
    except CapriAIRequestError:
        raise
    except Exception:
        raise CapriAIRequestError("AI provider request failed") from None


def send_message_to_capri(
    user_message: str,
    task_context: CapriTaskContextDTO | None = None,
    game_result: GameResultDTO | None = None,
    game_completion_required: bool = True,
    code_review: CodeReviewResultDTO | None = None,
):
    instructions = CAPRI_SYSTEM_PROMPT

    if task_context is not None:
        instructions += (
            "\n\nКонтекст задачи:\n"
            f"{task_context.model_dump_json(ensure_ascii=False, indent=2)}"
        )
    if game_result is not None:
        instructions += (
            "\n\nФактический результат выполнения игрового уровня CapriGameEngine:\n"
            f"{json.dumps(game_result.model_dump(mode='json'), ensure_ascii=False, indent=2)}"
            f"\nТребуется завершить игровой уровень: {game_completion_required}."
        )
    if code_review is not None:
        instructions += (
            "\n\nРезультат семантической проверки решения:\n"
            f"{code_review.model_dump_json(ensure_ascii=False, indent=2)}"
        )

    return request_capri_text(instructions, user_message)
