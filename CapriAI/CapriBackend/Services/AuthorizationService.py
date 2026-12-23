from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from Enums.CourseStatus import CourseStatus
from Enums.UserRole import UserRole
from Models.Course import Course
from Models.Lecture import Lecture
from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.User import User


def is_privileged(user: User | None) -> bool:
    return user is not None and user.role in (UserRole.ADMIN, UserRole.MODERATOR)


def can_view_course(user: User | None, course: Course) -> bool:
    return (
        course.status == CourseStatus.PUBLISHED
        or is_privileged(user)
        or (user is not None and course.author_id == user.id)
    )


def can_manage_course(user: User, course: Course) -> bool:
    if course.status in (CourseStatus.PUBLISHED, CourseStatus.ARCHIVED):
        return False
    if is_privileged(user):
        return True
    return (
        course.author_id == user.id
        and course.status in (CourseStatus.DRAFT, CourseStatus.REJECTED)
    )


def require_course_view(user: User | None, course: Course | None) -> Course:
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    if not can_view_course(user, course):
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def require_course_management(user: User, course: Course | None) -> Course:
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    if not can_manage_course(user, course):
        raise HTTPException(status_code=403, detail="Course cannot be modified by this user")
    return course


def get_course_for_lesson(db: Session, lesson_id: int) -> Course | None:
    statement = (
        select(Course)
        .join(Lesson, Lesson.course_id == Course.id)
        .where(Lesson.id == lesson_id)
    )
    return db.scalar(statement)


def get_course_for_task(db: Session, task_id: int) -> Course | None:
    statement = (
        select(Course)
        .join(Lesson, Lesson.course_id == Course.id)
        .join(LessonTask, LessonTask.lesson_id == Lesson.id)
        .where(LessonTask.id == task_id)
    )
    return db.scalar(statement)


def get_course_for_lecture(db: Session, lecture_id: int) -> Course | None:
    statement = (
        select(Course)
        .join(Lesson, Lesson.course_id == Course.id)
        .join(Lecture, Lecture.lesson_id == Lesson.id)
        .where(Lecture.id == lecture_id)
    )
    return db.scalar(statement)
