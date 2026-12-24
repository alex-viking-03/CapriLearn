from sqlalchemy import func, select
from sqlalchemy.orm import Session

from DTOs.ModelDTOs.CourseDTO import AddUpdateCourseDTO
from Enums.CourseStatus import CourseStatus
from Enums.UserRole import UserRole
from Models.AIConversation import AIConversation
from Models.Course import Course
from Models.Lesson import Lesson
from Models.LessonProgress import LessonProgress
from Models.LessonTask import LessonTask
from Models.User import User
from Services.LessonService import get_course_lessons_with_progress


def get_courses(
    db: Session,
    user: User | None = None,
    my_courses: bool = False,
    search: str | None = None,
    language: str | None = None,
    difficulty: int | None = None,
):
    statement = select(Course)
    if my_courses:
        if user is None:
            return []
        statement = statement.where(Course.author_id == user.id)
    else:
        statement = statement.where(Course.status == CourseStatus.PUBLISHED)

    if search:
        statement = statement.where(Course.title.ilike(f"%{search.strip()}%"))
    if language:
        statement = statement.where(Course.language == language)
    if difficulty is not None:
        statement = statement.where(Course.difficulty == difficulty)
    return db.scalars(statement.order_by(Course.id.desc())).all()


def get_courses_for_moderation(db: Session):
    statement = (
        select(Course)
        .where(Course.status == CourseStatus.PENDING_REVIEW)
        .order_by(Course.id)
    )
    return db.scalars(statement).all()


def get_course(db: Session, course_id: int):
    return db.get(Course, course_id)


def _lock_course(db: Session, course: Course) -> Course | None:
    statement = (
        select(Course)
        .where(Course.id == course.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalar(statement)


def add_course(db: Session, author: User, request: AddUpdateCourseDTO):
    course = Course(
        title=request.title,
        description=request.description,
        language=request.language,
        difficulty=request.difficulty,
        author_id=author.id,
        status=CourseStatus.DRAFT,
    )
    try:
        db.add(course)
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise
    return course


def update_course(db: Session, course: Course, user: User, request: AddUpdateCourseDTO):
    course = _lock_course(db, course)
    if course is None:
        return "not_found"
    if course.status in (CourseStatus.PUBLISHED, CourseStatus.ARCHIVED):
        return "status_locked"
    if user.role not in (UserRole.ADMIN, UserRole.MODERATOR):
        if course.author_id != user.id:
            return "forbidden"
        if course.status not in (CourseStatus.DRAFT, CourseStatus.REJECTED):
            return "status_locked"

    course.title = request.title
    course.description = request.description
    course.language = request.language
    course.difficulty = request.difficulty

    try:
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise
    return course


def delete_course(db: Session, course: Course, user: User):
    course = _lock_course(db, course)
    if course is None:
        return "not_found"
    if user.role not in (UserRole.ADMIN, UserRole.MODERATOR) and course.author_id != user.id:
        return "forbidden"

    # Lock the parent content rows so progress or AI history cannot be added
    # concurrently between the history check and the delete.
    lesson_ids = db.scalars(
        select(Lesson.id)
        .where(Lesson.course_id == course.id)
        .with_for_update()
    ).all()
    db.scalars(
        select(LessonTask.id)
        .where(LessonTask.lesson_id.in_(lesson_ids))
        .with_for_update()
    ).all()
    has_learning_history = db.scalar(
        select(LessonProgress.id)
        .join(Lesson, LessonProgress.lesson_id == Lesson.id)
        .where(Lesson.course_id == course.id)
        .limit(1)
        .with_for_update()
    ) is not None
    has_ai_history = db.scalar(
        select(AIConversation.id)
        .join(LessonTask, AIConversation.task_id == LessonTask.id)
        .join(Lesson, LessonTask.lesson_id == Lesson.id)
        .where(Lesson.course_id == course.id)
        .limit(1)
        .with_for_update()
    ) is not None
    if has_learning_history or has_ai_history:
        return "has_learning_history"

    try:
        db.delete(course)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return course


def submit_course_for_review(db: Session, course: Course, user: User):
    course = _lock_course(db, course)
    if course is None:
        return "not_found"
    if course.author_id != user.id:
        return "forbidden"
    if course.status != CourseStatus.DRAFT:
        return "invalid_transition"
    course.status = CourseStatus.PENDING_REVIEW
    try:
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise
    return course


def review_course(db: Session, course: Course, reviewer: User, approve: bool):
    course = _lock_course(db, course)
    if course is None:
        return "not_found"
    if course.status != CourseStatus.PENDING_REVIEW:
        return "invalid_transition"
    if course.author_id == reviewer.id and reviewer.role != UserRole.ADMIN:
        return "self_moderation_forbidden"
    course.status = CourseStatus.PUBLISHED if approve else CourseStatus.REJECTED
    try:
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise
    return course


def reset_rejected_course(db: Session, course: Course, user: User):
    course = _lock_course(db, course)
    if course is None:
        return "not_found"
    if course.author_id != user.id:
        return "forbidden"
    if course.status != CourseStatus.REJECTED:
        return "invalid_transition"
    course.status = CourseStatus.DRAFT
    try:
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise
    return course


def archive_course(db: Session, course: Course):
    course = _lock_course(db, course)
    if course is None:
        return "not_found"
    if course.status != CourseStatus.PUBLISHED:
        return "invalid_transition"
    course.status = CourseStatus.ARCHIVED
    try:
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise
    return course


def get_course_progress(db: Session, course_id: int, user_id: int):
    course = db.get(Course, course_id)
    if course is None:
        return "Course not found"
    if course.status != CourseStatus.PUBLISHED:
        return "Course not found"

    statement = (
        select(func.count(LessonProgress.id))
        .join(Lesson, LessonProgress.lesson_id == Lesson.id)
        .where(
            Lesson.course_id == course.id,
            LessonProgress.user_id == user_id,
            LessonProgress.is_completed.is_(True),
        )
    )
    completed_lessons = db.scalar(statement) or 0
    amount_of_lessons = db.scalar(
        select(func.count(Lesson.id)).where(Lesson.course_id == course.id)
    ) or 0
    percentage = completed_lessons / amount_of_lessons * 100 if amount_of_lessons else 0
    return {
        "course_id": course.id,
        "amount_of_tasks": amount_of_lessons,
        "completed_tasks": completed_lessons,
        "percentage": percentage,
    }


def get_whole_user_progress(db: Session, user_id: int):
    courses = get_courses(db)
    result = []
    for course in courses:
        progress = get_course_progress(db, course.id, user_id)
        if isinstance(progress, str):
            continue
        lesson_progress = get_course_lessons_with_progress(db, course.id, user_id)
        result.append({
            "course_id": course.id,
            "title": course.title,
            "difficulty": course.difficulty,
            "description": course.description,
            "language": course.language,
            "amount_of_tasks": progress["amount_of_tasks"],
            "completed_tasks": progress["completed_tasks"],
            "percentage": progress["percentage"],
            "has_progress": lesson_progress["has_progress"],
            "lessons": lesson_progress["lessons"],
            "next_lesson_id": lesson_progress["next_lesson_id"],
        })
    return result
