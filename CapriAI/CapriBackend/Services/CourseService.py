from sqlalchemy import func, select
from sqlalchemy.orm import Session

from DTOs.CourseDTO import AddUpdateCourseDTO
from Models.Course import Course
from Models.LessonProgress import LessonProgress
from Models.LectureTask import LectureTask
from Models.Lecture import Lecture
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

    statement = (select(func.count(LectureProgress.id))
               .join(Lecture, LectureProgress.lecture_id == Lecture.id)
               .where(
                   Lecture.course_id == course.id,
                   LectureProgress.user_id == user.id,
                   LectureProgress.is_completed.is_(True)
                   )
               )

    completed_tasks = db.scalar(statement) or 0

    amount_of_tasks = db.scalar(
        select(func.count(Lecture.id))
        .where(Lecture.course_id == course.id)
        ) or 0

    if amount_of_tasks != 0:
        percentage = completed_tasks / amount_of_tasks * 100
    else:
        percentage = 0

    return {
        "course_id": course.id,
        "amount_of_tasks": amount_of_tasks,
        "completed_tasks": completed_tasks,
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

        result.append({
            "course_id": course.id,
            "title": course.title,
            "difficulty": course.difficulty,
            "description": course.description,
            "language": course.language,
            "amount_of_tasks": progress["amount_of_tasks"],
            "completed_tasks": progress["completed_tasks"],
            "percentage": progress["percentage"]
            })

    return result