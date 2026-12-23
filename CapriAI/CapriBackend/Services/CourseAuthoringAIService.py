import json
import re

from pydantic import ValidationError

from DTOs.ModelDTOs.CourseAuthoringDTO import (
    CourseDraftResultDTO,
    GenerateCourseDraftRequestDTO,
    ReviseCourseDraftRequestDTO,
)
from Enums.ProgrammingLanguages import ProgrammingLanguages
from Prompts.CourseGenerationSystemPrompt import COURSE_GENERATION_SYSTEM_PROMPT
from Prompts.CourseRevisionSystemPrompt import COURSE_REVISION_SYSTEM_PROMPT
from Services.CapriAIService import CapriAIRequestError, request_capri_text


class CourseAuthoringAIError(RuntimeError):
    pass


def _request_draft_result(instructions: str, request_data: dict) -> CourseDraftResultDTO:
    try:
        response_text = request_capri_text(
            instructions=instructions,
            user_input=json.dumps(request_data, ensure_ascii=False, indent=2),
            json_schema=CourseDraftResultDTO.model_json_schema(mode="validation"),
            schema_name="capri_course_draft_result",
        )
        if not response_text:
            raise CourseAuthoringAIError("AI returned an empty response")
        start = response_text.find("{")
        end = response_text.rfind("}")
        if start < 0 or end < start:
            raise CourseAuthoringAIError("AI response was not JSON")
        result = CourseDraftResultDTO.model_validate_json(response_text[start : end + 1])
    except CapriAIRequestError:
        raise CourseAuthoringAIError("AI provider request failed") from None
    except (ValidationError, ValueError, TypeError):
        raise CourseAuthoringAIError("AI response could not be validated") from None
    return result


def generate_course_draft(request: GenerateCourseDraftRequestDTO) -> CourseDraftResultDTO:
    try:
        language = ProgrammingLanguages(request.language)
    except ValueError:
        return CourseDraftResultDTO(
            status="unsupported_language",
            message="Capri пока поддерживает только Python и C#.",
        )

    request_data = request.model_dump(mode="json")
    request_data["language"] = language.value
    result = _request_draft_result(COURSE_GENERATION_SYSTEM_PROMPT, request_data)
    if result.course is not None:
        if result.course.language != language:
            raise CourseAuthoringAIError("AI returned a course in a different language")
        if result.course.difficulty != request.difficulty:
            raise CourseAuthoringAIError("AI returned a course with a different difficulty")
        if len(result.course.lessons) != request.lesson_count:
            raise CourseAuthoringAIError("AI returned a different number of lessons")
    return result


def revise_course_draft(request: ReviseCourseDraftRequestDTO) -> CourseDraftResultDTO:
    result = _request_draft_result(
        COURSE_REVISION_SYSTEM_PROMPT,
        request.model_dump(mode="json"),
    )
    if result.course is not None:
        requested_language = _explicitly_requested_language(request.request)
        if requested_language is not None:
            if result.course.language != requested_language:
                raise CourseAuthoringAIError("AI did not apply the explicitly requested course language")
        elif result.course.language != request.course.language:
            raise CourseAuthoringAIError("AI changed the course language without a request")

        changes_difficulty, requested_difficulty = _explicitly_requested_difficulty(request.request)
        if not changes_difficulty and result.course.difficulty != request.course.difficulty:
            raise CourseAuthoringAIError("AI changed course difficulty without a request")
        if requested_difficulty is not None and requested_difficulty != result.course.difficulty:
            raise CourseAuthoringAIError("AI did not apply the explicitly requested difficulty")

        if not _requests_structure_change(request.request):
            _validate_preserved_structure(request.course, result.course)
    return result


def _explicitly_requested_language(text: str) -> ProgrammingLanguages | None:
    normalized = text.casefold()
    change_verb = re.search(
        r"поменя\w*|измен\w*|смен\w*|переключ\w*|перевед\w*|адаптиру\w*|передел\w*|перепиш\w*",
        normalized,
    )
    has_course_language_scope = re.search(r"язык|курс", normalized)
    if not change_verb or not (has_course_language_scope or "перевед" in normalized or "адаптиру" in normalized):
        return None

    if re.search(r"\bc\s*#\b|c\s*#|си\s*шарп", normalized):
        return ProgrammingLanguages.CSHARP
    if re.search(r"\bpython\b|пайтон", normalized):
        return ProgrammingLanguages.PYTHON
    return None


def _explicitly_requested_difficulty(text: str) -> tuple[bool, int | None]:
    normalized = text.casefold()
    numeric = re.search(
        r"(?:сложност\w*|уров\w*)(?:\s+курс\w*)?\s*(?:на|до|=|:)?\s*(\d+)",
        normalized,
    )
    if numeric:
        return True, int(numeric.group(1))

    asks_to_change = re.search(
        r"сделай|сниз\w*|пониз\w*|повыс\w*|увелич\w*|уменьш\w*|измени|измен\w*|поменя\w*",
        normalized,
    )
    mentions_difficulty = re.search(r"сложност\w*|сложнее|проще|уров\w*", normalized)
    return (True, None) if asks_to_change and mentions_difficulty else (False, None)


def _requests_structure_change(text: str) -> bool:
    return re.search(
        r"добав\w*|создай|создать|удал\w*|убер\w*|исключ\w*|сократ\w*|расшир\w*|перестав\w*|перемест\w*|поменяй местами|переимен\w*|назван\w*|перевед\w*|адаптиру\w*|перепиш\w*|передел\w*",
        text.casefold(),
    ) is not None


def _validate_preserved_structure(original, revised) -> None:
    if len(original.lessons) != len(revised.lessons):
        raise CourseAuthoringAIError("AI changed the lesson count without a request")
    for old_lesson, new_lesson in zip(original.lessons, revised.lessons):
        if old_lesson.title != new_lesson.title:
            raise CourseAuthoringAIError("AI changed a lesson title without a request")
        if len(old_lesson.lectures) != len(new_lesson.lectures):
            raise CourseAuthoringAIError("AI changed the lecture count without a request")
        if [item.title for item in old_lesson.lectures] != [item.title for item in new_lesson.lectures]:
            raise CourseAuthoringAIError("AI changed lecture sequence without a request")
        if len(old_lesson.tasks) != len(new_lesson.tasks):
            raise CourseAuthoringAIError("AI changed the task count without a request")
        if [item.title for item in old_lesson.tasks] != [item.title for item in new_lesson.tasks]:
            raise CourseAuthoringAIError("AI changed task sequence without a request")
