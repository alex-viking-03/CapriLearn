from sqlalchemy import func, select
from sqlalchemy.orm import Session

from DTOs.ModelDTOs.CourseDTO import AddUpdateCourseDTO

from Services.LessonService import get_course_lessons_with_progress

from Models.Course import Course
from Models.LessonProgress import LessonProgress
from Models.LessonTask import LessonTask
from Models.Lesson import Lesson
from Models.User import User

def get_courses(db: Session):
    statement = select(Course)
    return db.scalars(statement).all()

def get_course(db: Session, course_id: int):
    return db.get(Course, course_id)

def add_course(db: Session, title: str, description: str,
               language: str, difficulty: int):

    course = Course(
        title=title,
        description=description,
        language=language,
        difficulty=difficulty
    )

    try:
        db.add(course)
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise

    return course

def update_course(db: Session, course_id: int, request: AddUpdateCourseDTO):
    course = db.get(Course, course_id)

    if course is None:
        return None

    course.title = request.title
    course.description = request.description
    course.difficulty = request.difficulty
    course.language = request.language

    try:
        db.commit()
        db.refresh(course)
    except Exception:
        db.rollback()
        raise

    return course

def delete_course(db: Session, course_id: int):
    course = db.get(Course, course_id)

    if course is None:
        return None

    try:
        db.delete(course)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return course

def get_course_progress(db: Session, course_id: int, user_id: int):
    course = db.get(Course, course_id)

    if course is None:
        return "Course not found"

    user = db.get(User, user_id)

    if user is None:
        return "User not found"

    statement = (select(func.count(LessonProgress.id))
               .join(Lesson, LessonProgress.lesson_id == Lesson.id)
               .where(
                   Lesson.course_id == course.id,
                   LessonProgress.user_id == user.id,
                   LessonProgress.is_completed.is_(True)
                   )
               )

    completed_lessons = db.scalar(statement) or 0

    amount_of_lessons = db.scalar(
        select(func.count(Lesson.id))
        .where(Lesson.course_id == course.id)
        ) or 0

    if amount_of_lessons != 0:
        percentage = completed_lessons / amount_of_lessons * 100
    else:
        percentage = 0

    return {
        "course_id": course.id,
        "amount_of_tasks": amount_of_lessons,
        "completed_tasks": completed_lessons,
        "percentage": percentage
        }

def get_whole_user_progress(db: Session, user_id: int):
    user = db.get(User, user_id)

    if user is None:
        return "User not found"

    courses = get_courses(db)

    result = []

    for course in courses:
        progress = get_course_progress(db, course.id, user.id)

        if progress == "Course not found" or progress == "User not found":
            return progress

        lesson_progress = get_course_lessons_with_progress(
                            db,
                            course.id,
                            user.id
                        )

        result.append({
            "course_id": course.id,
            "title": course.title,
            "difficulty": course.difficulty,
            "description": course.description,
            "language": course.language,
            "amount_of_tasks": progress["amount_of_tasks"],
            "completed_tasks": progress["completed_tasks"],
            "percentage": progress["percentage"],
            "lessons": lesson_progress["lessons"],
            "next_lesson_id": lesson_progress["next_lesson_id"]
            })

    return result