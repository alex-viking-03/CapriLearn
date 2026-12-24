import json
import logging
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
from Prompts.GameAPIContext import CAPRI_GAME_API_CONTEXT
from Services.CapriAIService import CapriAIRequestError, request_capri_text

logger = logging.getLogger(__name__)


class CourseAuthoringAIError(RuntimeError):
    def __init__(self, message: str, http_status: int = 502, stage: str = "validation"):
        super().__init__(message)
        self.http_status = http_status
        self.stage = stage


def _request_draft_result(instructions: str, request_data: dict) -> CourseDraftResultDTO:
    try:
        response_text = request_capri_text(
            instructions=instructions,
            user_input=json.dumps(request_data, ensure_ascii=False, indent=2),
            json_schema=CourseDraftResultDTO.model_json_schema(mode="validation"),
            schema_name="capri_course_draft_result",
        )
    except CapriAIRequestError as ex:
        temporary = ex.timed_out or ex.provider_status == 429 or (
            ex.provider_status is not None and ex.provider_status >= 500
        )
        logger.error(
            "Course authoring failed at provider stage: type=%s provider_status=%s timed_out=%s",
            type(ex).__name__,
            ex.provider_status,
            ex.timed_out,
        )
        raise CourseAuthoringAIError(
            "AI provider is temporarily unavailable" if temporary else "AI provider request failed",
            http_status=503 if temporary else 502,
            stage="provider",
        ) from ex

    if not response_text:
        logger.error("Course authoring failed at response stage: empty model response")
        raise CourseAuthoringAIError("AI returned an empty response", stage="empty_response")
    start = response_text.find("{")
    end = response_text.rfind("}")
    if start < 0 or end < start:
        logger.error("Course authoring failed at JSON extraction stage: no JSON object in model response")
        raise CourseAuthoringAIError("AI response was not JSON", stage="json_extraction")
    response_json = response_text[start : end + 1]
    try:
        response_shape = json.loads(response_json)
    except json.JSONDecodeError:
        response_shape = None
    if isinstance(response_shape, dict):
        status = response_shape.get("status")
        has_course = response_shape.get("course") is not None
        if (status == "ready") != has_course:
            logger.error(
                "Course authoring response violated status/course invariant: status=%s course_present=%s",
                str(status)[:50],
                has_course,
            )
    normalized_json = _normalize_ai_order_fields(response_json)
    try:
        result = CourseDraftResultDTO.model_validate_json(normalized_json)
    except ValidationError as ex:
        errors = ex.errors(include_input=False)
        logger.error("Course authoring failed at Pydantic validation stage: errors=%s", errors[:20])
        raise CourseAuthoringAIError("AI response could not be validated", stage="pydantic_validation") from ex
    except (ValueError, TypeError) as ex:
        logger.error(
            "Course authoring failed at JSON parsing stage: type=%s message=%s",
            type(ex).__name__,
            str(ex)[:500],
        )
        raise CourseAuthoringAIError("AI response could not be parsed", stage="json_parsing") from ex
    return result


def _normalize_ai_order_fields(response_json: str) -> str:
    """Use each AI JSON array's sequence as the canonical order for its items."""
    try:
        payload = json.loads(response_json)
    except json.JSONDecodeError:
        return response_json

    course = payload.get("course") if isinstance(payload, dict) else None
    if not isinstance(course, dict) or not isinstance(course.get("lessons"), list):
        return response_json

    changed_paths: list[str] = []

    def normalize_items(items: list, path: str) -> None:
        if not items or not all(
            isinstance(item, dict)
            and "order" in item
            and type(item["order"]) is int
            for item in items
        ):
            return
        expected = list(range(1, len(items) + 1))
        actual = [item["order"] for item in items]
        if actual == expected:
            return
        for item, order in zip(items, expected):
            item["order"] = order
        changed_paths.append(path)

    lessons = course["lessons"]
    normalize_items(lessons, "course.lessons")
    for lesson_index, lesson in enumerate(lessons):
        if not isinstance(lesson, dict):
            continue
        for collection in ("lectures", "tasks"):
            items = lesson.get(collection)
            if isinstance(items, list):
                normalize_items(items, f"course.lessons[{lesson_index}].{collection}")

    if changed_paths:
        logger.warning("Normalized non-sequential AI order values using JSON array order: paths=%s", changed_paths)
        return json.dumps(payload, ensure_ascii=False)
    return response_json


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
    request_data["game_api"] = CAPRI_GAME_API_CONTEXT
    result = _request_draft_result(COURSE_GENERATION_SYSTEM_PROMPT, request_data)
    if result.course is not None:
        if result.course.language != language:
            logger.error(
                "Generated course failed language check: expected=%s actual=%s",
                language.value,
                result.course.language.value,
            )
            raise CourseAuthoringAIError("AI returned a course in a different language", stage="language_check")
        if result.course.difficulty != request.difficulty:
            logger.error(
                "Generated course failed difficulty check: expected=%s actual=%s",
                request.difficulty,
                result.course.difficulty,
            )
            raise CourseAuthoringAIError("AI returned a course with a different difficulty", stage="difficulty_check")
        if len(result.course.lessons) != request.lesson_count:
            logger.error(
                "Generated course failed lesson-count check: expected=%s actual=%s",
                request.lesson_count,
                len(result.course.lessons),
            )
            raise CourseAuthoringAIError("AI returned a different number of lessons", stage="lesson_count_check")
    return result


def revise_course_draft(request: ReviseCourseDraftRequestDTO) -> CourseDraftResultDTO:
    request_data = request.model_dump(mode="json")
    request_data["game_api"] = CAPRI_GAME_API_CONTEXT
    result = _request_draft_result(
        COURSE_REVISION_SYSTEM_PROMPT,
        request_data,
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
