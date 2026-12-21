from Database import Base, engine

from Models.Course import Course
from Models.LessonTask import LessonTask
from Models.TaskTestCase import TaskTestCase
from Models.User import User
from Models.LessonProgress import LessonProgress
from Models.Lecture import Lecture
from Models.Lesson import Lesson
from Models.AIMessage import AIMessage
from Models.AIConversation import AIConversation
from Models.GameLevel import GameLevel

Base.metadata.create_all(engine)

print("Database initialized!")