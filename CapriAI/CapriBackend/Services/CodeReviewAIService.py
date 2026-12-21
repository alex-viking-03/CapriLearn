from openrouter import OpenRouter

from dataclasses import asdict
import json

from pydantic import ValidationError

from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO

from Enums.Verdict import Verdict

from Config import OPENROUTER_KEY

from Prompts.CodeReviewSystemPrompt import CODE_REVIEW_SYSTEM_PROMPT

def create_uncertain_result(explanation: str) -> CodeReviewResultDTO:
    return CodeReviewResultDTO(
        verdict = Verdict.UNCERTAIN,
        explanation=explanation,
        violations=[]
    )

def review_student_code(
    code: str,
    task_context: CapriTaskContextDTO,
    checkup_result: CodeExecutionResult) -> CodeReviewResultDTO:
    task_context_string = task_context.model_dump_json(indent=2, ensure_ascii=False)
    checkup_result_string = json.dumps(
        {
            "response": checkup_result.response.model_dump(mode="json"),
            "context": asdict(checkup_result.context)
        },
        ensure_ascii=False,
        indent=2
    )

    with OpenRouter(api_key=OPENROUTER_KEY) as client:
        result = client.responses.send(
            model="openrouter/auto",
            
            instructions=f"""
{CODE_REVIEW_SYSTEM_PROMPT}\n\n
Полный контекст текущего задания:\n
{task_context_string}\n
\nРезультат выполнения игрового уровня:\n
{checkup_result_string}""",
            
            input=code)

        if result.status != "completed":
            message = result.error.message if result.error else f"Response ended with status: {result.status}"
            raise RuntimeError(message)

        message = next(
            (item for item in result.output if item.type == "message"),
            None
        )

        if message is None:
            return create_uncertain_result("ИИ не вернул сообщение")

        result = []

        for part in message.content:
            if part.type == "output_text":
                result.append(part.text)

        if not result:
            return create_uncertain_result("ИИ не вернул текст проверки")
        
        result = "\n".join(result)
        
        result = result[result.find("{"):result.rfind("}") + 1]

        try:
            return CodeReviewResultDTO.model_validate_json(result)
        except (json.JSONDecodeError, ValidationError):
            return create_uncertain_result("Не удалось корректно обработать результат проверки ИИ")