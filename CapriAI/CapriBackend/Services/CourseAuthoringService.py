import logging

from sqlalchemy.orm import Session

from DTOs.ModelDTOs.CourseAuthoringDTO import CourseSubmissionResponseDTO
from DTOs.ModelDTOs.GeneratedCourseDTO import GeneratedCourseDTO
from Enums.CourseStatus import CourseStatus
from Models.Course import Course
from Models.GameLevel import GameLevel
from Models.Lecture import Lecture
from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.User import User

logger = logging.getLogger(__name__)


def submit_generated_course(
    db: Session,
    author: User,
    course_draft: GeneratedCourseDTO,
) -> CourseSubmissionResponseDTO:
    if not author.is_active:
        raise PermissionError("Inactive users cannot submit courses")

    course_draft = _assign_game_level_entity_ids(course_draft)

    course = Course(
        title=course_draft.title,
        description=course_draft.description,
        language=course_draft.language,
        difficulty=course_draft.difficulty,
        author_id=author.id,
        status=CourseStatus.PENDING_REVIEW,
    )
    try:
        db.add(course)
        db.flush()

        for lesson_data in course_draft.lessons:
            lesson = Lesson(
                course_id=course.id,
                title=lesson_data.title,
                description=(
                    f"{lesson_data.description}\n\n"
                    f"Цель урока: {lesson_data.learning_goal}"
                ),
                order=lesson_data.order,
            )
            db.add(lesson)
            db.flush()

            for lecture_data in lesson_data.lectures:
                db.add(
                    Lecture(
                        lesson_id=lesson.id,
                        title=lecture_data.title,
                        explanation=lecture_data.explanation,
                        code_example=lecture_data.code_example,
                        order=lecture_data.order,
                    )
                )

            for task_data in lesson_data.tasks:
                task = LessonTask(
                    lesson_id=lesson.id,
                    title=task_data.title,
                    description=task_data.description,
                    instructions=task_data.instructions,
                    starter_code=task_data.starter_code,
                    order=task_data.order,
                    game_level_is_required=task_data.game_level_is_required,
                )
                db.add(task)
                db.flush()

                if task_data.game_level is not None:
                    level = task_data.game_level
                    db.add(
                        GameLevel(
                            task_id=task.id,
                            width=level.width,
                            height=level.height,
                            entities=[entity.model_dump(mode="json", by_alias=True) for entity in level.entities],
                            mechanics=level.mechanics.model_dump(mode="json", by_alias=True),
                        )
                    )

        course_id = course.id
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Generated course submission failed")
        raise

    return CourseSubmissionResponseDTO(
        id=course_id,
        author_id=author.id,
        status=CourseStatus.PENDING_REVIEW.value,
        course=course_draft,
    )


def _assign_game_level_entity_ids(course_draft: GeneratedCourseDTO) -> GeneratedCourseDTO:
    normalized = course_draft.model_copy(deep=True)
    for lesson in normalized.lessons:
        for task in lesson.tasks:
            if task.game_level is None:
                continue
            entities = task.game_level.entities
            reserved = {entity.id for entity in entities if entity.id is not None and entity.id > 0}
            assigned: set[int] = set()
            next_id = 1
            for entity in entities:
                if entity.id is None or entity.id <= 0:
                    while next_id in reserved or next_id in assigned:
                        next_id += 1
                    entity.id = next_id
                    next_id += 1
                assigned.add(entity.id)
    return normalized
