import json
import logging
import re

import httpx
from openrouter import OpenRouter
from openrouter.errors import OpenRouterError
from openrouter.utils.retries import BackoffStrategy, RetryConfig

from Config import OPENROUTER_KEY
from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO
from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from Prompts.CapriSystemPrompt import CAPRI_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class CapriAIRequestError(RuntimeError):
    """A provider request failed or returned no completed response."""

    def __init__(self, message: str, provider_status: int | None = None, timed_out: bool = False):
        super().__init__(message)
        self.provider_status = provider_status
        self.timed_out = timed_out


def _safe_provider_detail(value: str) -> str:
    value = re.sub(r"(?i)(bearer\s+)[^\s,;]+", r"\1[REDACTED]", value)
    value = re.sub(r"(?i)\bsk-or-v1-[a-z0-9]+\b", "[REDACTED]", value)
    value = re.sub(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+\b", "[REDACTED]", value)
    value = re.sub(r"(?i)(api[_-]?key\s*[:=]\s*)[^\s,;]+", r"\1[REDACTED]", value)
    return value[:1000]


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
            logger.error(
                "OpenRouter Responses API returned non-completed response: status=%s type=%s",
                response.status,
                "response_status",
            )
            raise CapriAIRequestError("AI provider did not complete the request")

        message = next((item for item in response.output if item.type == "message"), None)
        if message is None:
            return ""
        return "\n".join(part.text for part in message.content if part.type == "output_text")
    except CapriAIRequestError:
        raise
    except OpenRouterError as ex:
        detail = _safe_provider_detail(ex.body or ex.message or "No response body")
        logger.error(
            "OpenRouter Responses API HTTP failure: status=%s type=%s detail=%s",
            ex.status_code,
            type(ex).__name__,
            detail,
        )
        raise CapriAIRequestError(
            "AI provider request failed",
            provider_status=ex.status_code,
            timed_out=ex.status_code in (408, 504),
        ) from ex
    except httpx.TimeoutException as ex:
        logger.error("OpenRouter Responses API timed out: type=%s message=%s", type(ex).__name__, _safe_provider_detail(str(ex)))
        raise CapriAIRequestError("AI provider request timed out", timed_out=True) from ex
    except Exception as ex:
        logger.error(
            "OpenRouter Responses API transport/client failure: type=%s message=%s",
            type(ex).__name__,
            _safe_provider_detail(str(ex)),
        )
        raise CapriAIRequestError("AI provider request failed") from ex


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
