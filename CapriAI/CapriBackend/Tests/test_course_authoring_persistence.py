import sys
import unittest
from pathlib import Path

from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from Database import Base
from DTOs.ModelDTOs.GeneratedCourseDTO import GeneratedCourseDTO
from Enums.CourseStatus import CourseStatus
from Enums.ProgrammingLanguages import ProgrammingLanguages
from Enums.UserRole import UserRole
from Models.AIConversation import AIConversation  # Register SQLAlchemy relationship targets.
from Models.AIMessage import AIMessage
from Models.Course import Course
from Models.GameLevel import GameLevel
from Models.Lecture import Lecture
from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.User import User
from Services.CourseAuthoringService import submit_generated_course


class CourseAuthoringPersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(
            cls.engine,
            tables=[User.__table__, Course.__table__, Lesson.__table__, Lecture.__table__, LessonTask.__table__, GameLevel.__table__],
        )

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        self.db = Session(self.engine)
        self.db.query(GameLevel).delete()
        self.db.query(LessonTask).delete()
        self.db.query(Lecture).delete()
        self.db.query(Lesson).delete()
        self.db.query(Course).delete()
        self.db.query(User).delete()
        self.author = User(username="writer", email="writer@test", password_hash="x", role=UserRole.STUDENT, is_active=True)
        self.db.add(self.author)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    @staticmethod
    def draft():
        return GeneratedCourseDTO.model_validate(
            {
                "title": "Python basics",
                "description": "A compact course for unit tests.",
                "language": "Python",
                "difficulty": 1,
                "lessons": [
                    {
                        "title": "First lesson",
                        "description": "Introduction",
                        "learning_goal": "Learn the basics",
                        "order": 1,
                        "lectures": [
                            {
                                "title": "Printing",
                                "explanation": "This explanation is long enough for validation.",
                                "code_example": "```python\nif ready:\n    print('hello')\nelse:\n    print('wait')\n```",
                                "order": 1,
                            }
                        ],
                        "tasks": [
                            {
                                "title": "Move player",
                                "description": "Move a player through a small level.",
                                "instructions": "Reach the exit after collecting the item.",
                                "starter_code": "",
                                "order": 1,
                                "game_level_is_required": True,
                                "game_level": {
                                    "width": 5,
                                    "height": 5,
                                    "entities": [
                                        {"Type": "Player", "X": 0, "Y": 0},
                                        {"Id": 1, "Type": "Wall", "X": 1, "Y": 0},
                                        {"Type": "Exit", "X": 4, "Y": 4},
                                    ],
                                    "mechanics": {
                                        "CollectItems": True,
                                        "ExitRequiresAllItems": True,
                                        "WallCollision": True,
                                    },
                                },
                            }
                        ],
                    }
                ],
            }
        )

    def test_submit_persists_hierarchy_as_pending_review_with_author_and_unique_ids(self):
        result = submit_generated_course(self.db, self.author, self.draft())

        self.assertEqual(result.status, CourseStatus.PENDING_REVIEW.value)
        self.assertEqual(result.author_id, self.author.id)
        course = self.db.get(Course, result.id)
        self.assertEqual(course.author_id, self.author.id)
        self.assertEqual(course.status, CourseStatus.PENDING_REVIEW)
        level = self.db.scalar(select(GameLevel))
        task = self.db.scalar(select(LessonTask))
        self.assertTrue(task.game_level_is_required)
        ids = [entity["Id"] for entity in level.entities]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {1, 2, 3})
        self.assertEqual(self.db.scalar(select(func.count(Lecture.id))), 1)
        lecture = self.db.scalar(select(Lecture))
        self.assertEqual(
            lecture.code_example,
            "```python\nif ready:\n    print('hello')\nelse:\n    print('wait')\n```",
        )

    def test_failed_child_flush_rolls_back_entire_submission(self):
        def fail_task_flush(session, _flush_context, _instances):
            if any(isinstance(row, LessonTask) for row in session.new):
                raise RuntimeError("simulated child insert failure")

        event.listen(self.db, "before_flush", fail_task_flush)
        try:
            with self.assertRaises(RuntimeError):
                submit_generated_course(self.db, self.author, self.draft())
        finally:
            event.remove(self.db, "before_flush", fail_task_flush)

        self.assertEqual(self.db.scalar(select(func.count(Course.id))), 0)
        self.assertEqual(self.db.scalar(select(func.count(Lesson.id))), 0)
        self.assertEqual(self.db.scalar(select(func.count(Lecture.id))), 0)


if __name__ == "__main__":
    unittest.main()
