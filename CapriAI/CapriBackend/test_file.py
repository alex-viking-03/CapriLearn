from Services.CodeReviewAIService import review_student_code

from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeExecutionContext import CodeExecutionContext
from DTOs.CodeDTOs.CodeSubmissionResponseDTO import CodeSubmissionResponseDTO

from Enums.ProgrammingLanguages import ProgrammingLanguages


task_context = CapriTaskContextDTO(
    task_id=1,
    task_title="Вывод имени",
    task_description="Создай переменную name и присвой ей строку Capri.",
    task_instructions="Выведи значение переменной name на экран.",
    language=ProgrammingLanguages.PYTHON
)

# Имитируем ситуацию, когда тесты пройдены,
# хотя решение семантически неправильное.
checkup_result = CodeExecutionResult(
    response=CodeSubmissionResponseDTO(
        is_correct=True,
        passed_tests=1,
        total_tests=1,
        message="Все тесты пройдены"
    ),
    context=CodeExecutionContext(
        is_correct=True,
        passed_tests=1,
        total_tests=1,
        stdout="Capri",
        stderr="",
        error_message=None,
        timed_out=False
    )
)

code = '''name = "Capri"
print("Capri")'''

result = review_student_code(
    code=code,
    task_context=task_context,
    checkup_result=checkup_result
)

print("\nРезультат проверки:")
print("Вердикт:", result.verdict.value)
print("Объяснение:", result.explanation)
print("Нарушения:")

for violation in result.violations:
    print(f"- {violation.requirement}: {violation.reason}")