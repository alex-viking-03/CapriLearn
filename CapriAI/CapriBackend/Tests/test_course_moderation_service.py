import sys
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from Database import Base
from Enums.CourseStatus import CourseStatus
from Enums.ProgrammingLanguages import ProgrammingLanguages
from Enums.UserRole import UserRole
from Models.AIMessage import AIMessage  # Register SQLAlchemy relationship targets.
from Models.Course import Course
from Models.GameLevel import GameLevel  # Register SQLAlchemy relationship targets.
from Models.User import User
from Services.CourseService import archive_course, reset_rejected_course, review_course, submit_course_for_review


class CourseModerationServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine, tables=[User.__table__, Course.__table__])

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        self.db = Session(self.engine)
        self.db.query(Course).delete()
        self.db.query(User).delete()
        self.author = User(username="author", email="author@test", password_hash="x", role=UserRole.STUDENT, is_active=True)
        self.moderator = User(username="moderator", email="moderator@test", password_hash="x", role=UserRole.MODERATOR, is_active=True)
        self.admin = User(username="admin", email="admin@test", password_hash="x", role=UserRole.ADMIN, is_active=True)
        self.db.add_all([self.author, self.moderator, self.admin])
        self.db.commit()
        self.course = Course(
            title="Course",
            description="A course used by unit tests",
            language=ProgrammingLanguages.PYTHON,
            difficulty=1,
            author_id=self.author.id,
            status=CourseStatus.DRAFT,
        )
        self.db.add(self.course)
        self.db.commit()
        self.db.refresh(self.course)

    def tearDown(self):
        self.db.close()

    def test_author_can_submit_draft_and_moderator_can_publish(self):
        result = submit_course_for_review(self.db, self.course, self.author)
        self.assertEqual(result.status, CourseStatus.PENDING_REVIEW)
        result = review_course(self.db, result, self.moderator, approve=True)
        self.assertEqual(result.status, CourseStatus.PUBLISHED)

    def test_moderator_can_reject_and_author_can_reset_to_draft(self):
        submit_course_for_review(self.db, self.course, self.author)
        result = review_course(self.db, self.course, self.moderator, approve=False)
        self.assertEqual(result.status, CourseStatus.REJECTED)
        result = reset_rejected_course(self.db, result, self.author)
        self.assertEqual(result.status, CourseStatus.DRAFT)

    def test_moderator_cannot_review_own_course_but_admin_can(self):
        self.course.author_id = self.moderator.id
        self.course.status = CourseStatus.PENDING_REVIEW
        self.db.commit()
        self.assertEqual(review_course(self.db, self.course, self.moderator, approve=True), "self_moderation_forbidden")

        self.course.author_id = self.admin.id
        self.db.commit()
        result = review_course(self.db, self.course, self.admin, approve=True)
        self.assertEqual(result.status, CourseStatus.PUBLISHED)

    def test_student_cannot_review_course(self):
        self.course.status = CourseStatus.PENDING_REVIEW
        self.db.commit()
        result = review_course(self.db, self.course, self.author, approve=True)
        self.assertEqual(result, "self_moderation_forbidden")

    def test_second_review_is_rejected_after_status_transition(self):
        self.course.status = CourseStatus.PENDING_REVIEW
        self.db.commit()
        review_course(self.db, self.course, self.moderator, approve=True)
        result = review_course(self.db, self.course, self.admin, approve=False)
        self.assertEqual(result, "invalid_transition")

    def test_archive_is_only_allowed_after_publication(self):
        self.assertEqual(archive_course(self.db, self.course), "invalid_transition")
        self.course.status = CourseStatus.PUBLISHED
        self.db.commit()
        result = archive_course(self.db, self.course)
        self.assertEqual(result.status, CourseStatus.ARCHIVED)


if __name__ == "__main__":
    unittest.main()
