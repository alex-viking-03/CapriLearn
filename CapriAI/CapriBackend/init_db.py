from Database import Base, engine

from Models.Course import Course
from Models.LectureTask import LectureTask
from Models.TaskTestCase import TaskTestCase
from Models.User import User
from Models.LessonProgress import LessonProgress
from Models.Lecture import Lecture
from Models.Lesson import Lesson

Base.metadata.create_all(engine)

print("Database initialized!")