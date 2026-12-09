from dataclasses import dataclass
from DTOs.CodeDTOs.CodeSubmissionResponseDTO import CodeSubmissionResponseDTO
from DTOs.CodeDTOs.CodeExecutionContext import CodeExecutionContext

@dataclass
class CodeExecutionResult:
    response: CodeSubmissionResponseDTO
    context: CodeExecutionContext