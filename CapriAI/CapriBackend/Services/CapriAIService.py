from openrouter import OpenRouter

from dataclasses import asdict
import json

from Config import OPENROUTER_KEY
from Prompts.CapriSystemPrompt import CAPRI_SYSTEM_PROMPT

from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO

def send_message_to_capri(user_message: str,
                          task_context: CapriTaskContextDTO | None = None,
                          checkup_results: CodeExecutionResult | None = None,
                          code_review: CodeReviewResultDTO | None = None):
    instructions = CAPRI_SYSTEM_PROMPT
    
    if task_context is not None:
       task_context_text = task_context.model_dump_json(ensure_ascii=False, indent=2)
       instructions += f"\n\nПолный контекст текущего задания:\n{task_context_text}"

    if checkup_results is not None:
        checkup_results_text = json.dumps(
                {
                    "response": checkup_results.response.model_dump(),
                    "context": asdict(checkup_results.context)
                },
            ensure_ascii=False,
            indent=2
        )

        instructions += f"\n\nРезультат выполнения игрового уровня:\n{checkup_results_text}"

    if code_review is not None:
        code_review_text = code_review.model_dump_json(ensure_ascii=False, indent=2)
        instructions += f"\n\nРезультат семантической проверки:\n{code_review_text}"

    with OpenRouter(api_key=OPENROUTER_KEY) as client:
        response = client.responses.send(
            model = "openrouter/auto",
            instructions=instructions,
            input = user_message)

        if response.status != "completed":
            message = response.error.message if response.error else f"Response ended with status: {response.status}"
            raise RuntimeError(message)

        message = next(item for item in response.output if item.type == "message")

        message = message.content

        result = []

        for part in message:
            if part.type == "output_text":
                result.append(part.text)

        return "\n".join(result)