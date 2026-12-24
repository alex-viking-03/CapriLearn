"""Destructive-scope guarded MySQL integration tests for capri_test only.

Run this module explicitly with:
    python -m unittest Tests.test_mysql_integration -v

The tests never create or drop schema. Every inserted root user has an
integration_test_ identifier and is removed by its own test teardown.
"""

import os
import sys
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, event, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parents[1]
CONFIG_FILE = (PROJECT_ROOT / ".env.codex").resolve()

# Explicit test selection only. Do not import the application's global engine:
# other modules can be imported before this file and initialize it for capri.
os.environ["CAPRI_DATABASE_TARGET"] = "capri_test"
os.environ["CAPRI_DATABASE_CONFIG_FILE"] = str(CONFIG_FILE)
os.environ.setdefault("CAPRI_JWT_SECRET", "integration-test-only-secret-at-least-32-bytes")
if not CONFIG_FILE.is_file():
    raise RuntimeError("MySQL integration tests require the project .env.codex file")
load_dotenv(CONFIG_FILE, override=False)

DATABASE_URL = os.environ.get("CAPRI_DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("CAPRI_DATABASE_URL is missing from the explicit capri_test configuration")
TEST_URL = make_url(DATABASE_URL)


def _assert_safe_target(engine_url=None):
    if os.environ.get("CAPRI_DATABASE_TARGET") != "capri_test":
        raise RuntimeError("Integration test stopped: CAPRI_DATABASE_TARGET is not capri_test")
    if Path(os.environ.get("CAPRI_DATABASE_CONFIG_FILE", "")).resolve() != CONFIG_FILE:
        raise RuntimeError("Integration test stopped: unexpected database config file")
    url = engine_url or TEST_URL
    checks = (
        url.drivername == "mysql+pymysql",
        url.host == "127.0.0.1",
        url.port == 3306,
        url.database == "capri_test",
        url.username == "capri_agent",
        bool(url.password),
    )
    if not all(checks):
        raise RuntimeError("Integration test stopped: database URL failed capri_test safety checks")


# Validate before creating any SQLAlchemy Engine.
_assert_safe_target()
ENGINE = create_engine(TEST_URL, echo=False, pool_pre_ping=True, hide_parameters=True)

sys.path.insert(0, str(BACKEND_DIR))
from Controllers.AuthController import login, register
from DTOs.GameDTOs.GameLevelDTO import GameLevelCreateDTO
from DTOs.ModelDTOs.CourseDTO import AddUpdateCourseDTO
from DTOs.ModelDTOs.GeneratedCourseDTO import GeneratedCourseDTO
from DTOs.ModelDTOs.LectureDTO import AddUpdateLectureDTO
from DTOs.ModelDTOs.LessonDTO import AddUpdateLessonDTO
from DTOs.ModelDTOs.TaskDTO import AddUpdateTaskDTO
from DTOs.ModelDTOs.UserDTO import LogInDTO, RegisterDTO
from Dependencies.Auth import get_current_user
from Enums.AIRoles import AIRoles
from Enums.CourseStatus import CourseStatus
from Enums.ProgrammingLanguages import ProgrammingLanguages
from Enums.UserRole import UserRole
from Models.AIConversation import AIConversation
from Models.AIMessage import AIMessage
from Models.Course import Course
from Models.GameLevel import GameLevel
from Models.Lecture import Lecture
from Models.Lesson import Lesson
from Models.LessonProgress import LessonProgress
from Models.LessonTask import LessonTask
from Models.User import User
from Security.TokenService import decode_access_token
from Services import CourseService, CourseAuthoringService, GameLevelService, LectureService, LessonProgressService, LessonService, TaskService
from Services.CapriConversationService import add_message, get_conversation_history, get_or_create_conversation


class MySQLIntegrationCase(unittest.TestCase):
    def setUp(self):
        _assert_safe_target(ENGINE.url)
        self.db = Session(ENGINE)
        self.owned_user_ids = []
        self.tag = uuid.uuid4().hex[:16]
        self.owner = self.create_user()

    def tearDown(self):
        try:
            self.db.rollback()
            if self.owned_user_ids:
                # Deleting only this test's uniquely generated users lets the
                # existing FK cascades clean only their own dependent records.
                self.db.execute(delete(User).where(User.id.in_(self.owned_user_ids)))
                self.db.commit()
        finally:
            self.db.close()

    def create_user(self, role=UserRole.STUDENT):
        user = User(
            username=f"integration_test_{self.tag}_{len(self.owned_user_ids)}",
            email=f"integration_test_{self.tag}_{len(self.owned_user_ids)}@example.test",
            password_hash="integration_test_not_a_real_credential_hash",
            role=role,
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        self.owned_user_ids.append(user.id)
        return user

    def create_course(self, status=CourseStatus.DRAFT, owner=None):
        owner = owner or self.owner
        course = Course(
            title=f"integration_test_course_{self.tag}",
            description="Integration-test-owned course row",
            language=ProgrammingLanguages.PYTHON,
            difficulty=1,
            author_id=owner.id,
            status=status,
        )
        self.db.add(course)
        self.db.commit()
        self.db.refresh(course)
        return course

    def create_lesson(self, course, order=1):
        lesson = Lesson(
            course_id=course.id,
            title=f"integration_test_lesson_{self.tag}_{order}",
            description="Integration-test-owned lesson",
            order=order,
        )
        self.db.add(lesson)
        self.db.commit()
        self.db.refresh(lesson)
        return lesson

    def create_task(self, lesson, order=1):
        task = LessonTask(
            lesson_id=lesson.id,
            title=f"integration_test_task_{self.tag}_{order}",
            description="Integration-test-owned task description",
            instructions="Integration-test-owned task instructions",
            starter_code="",
            order=order,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task


class MySQLConnectionSmokeTests(MySQLIntegrationCase):
    def test_insert_read_and_delete_only_its_unique_user(self):
        user_id = self.owner.id
        selected = self.db.scalar(select(User).where(User.id == user_id))
        self.assertIsNotNone(selected)
        self.assertTrue(selected.username.startswith("integration_test_"))
        self.db.execute(delete(User).where(User.id == user_id))
        self.db.commit()
        self.owned_user_ids.remove(user_id)
        self.assertIsNone(self.db.scalar(select(User).where(User.id == user_id)))


class MySQLAuthenticationTests(MySQLIntegrationCase):
    def test_fastapi_auth_endpoints_use_mysql_dependency(self):
        _assert_safe_target(ENGINE.url)
        from Database import get_db
        from main import app

        def override_db():
            _assert_safe_target(ENGINE.url)
            with Session(ENGINE) as db:
                yield db

        app.dependency_overrides[get_db] = override_db
        try:
            with TestClient(app) as client:
                registered = client.post(
                    "/api/auth/register",
                    json={
                        "username": f"integration_test_{self.tag}_http",
                        "email": f"integration_test_{self.tag}_http@example.test",
                        "password": "integration-test-password",
                    },
                )
                self.assertEqual(registered.status_code, 200, registered.text)
                user_id = registered.json()["id"]
                self.owned_user_ids.append(user_id)
                login_result = client.post(
                    "/api/auth/login",
                    json={
                        "email": f"integration_test_{self.tag}_http@example.test",
                        "password": "integration-test-password",
                    },
                )
                self.assertEqual(login_result.status_code, 200, login_result.text)
                profile = client.get(
                    "/api/users/me",
                    headers={"Authorization": f"Bearer {login_result.json()['access_token']}"},
                )
                self.assertEqual(profile.status_code, 200, profile.text)
                self.assertEqual(profile.json()["id"], user_id)
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_registration_login_and_jwt_user_lookup_use_mysql(self):
        request = RegisterDTO(
            username=f"integration_test_{self.tag}_registered",
            email=f"integration_test_{self.tag}_registered@example.test",
            password="integration-test-password",
        )
        try:
            response = register(request, self.db)
        except Exception:
            # register_user may commit successfully before token issuance fails.
            created = self.db.scalar(select(User).where(User.email == request.email))
            if created is not None and created.id not in self.owned_user_ids:
                self.owned_user_ids.append(created.id)
            raise
        self.owned_user_ids.append(response.id)
        self.assertEqual(self.db.get(User, response.id).email, request.email)
        self.assertEqual(decode_access_token(response.access_token), response.id)

        login_response = login(LogInDTO(email=request.email, password=request.password), self.db)
        credentials = type("BearerCredentials", (), {"scheme": "Bearer", "credentials": login_response.access_token})()
        current = get_current_user(credentials, self.db)
        self.assertEqual(current.id, response.id)

    def test_duplicate_username_and_email_return_conflicts(self):
        for username, email in (
            (f"integration_test_{self.tag}_other", self.owner.email),
            (self.owner.username, f"integration_test_{self.tag}_other@example.test"),
        ):
            with self.subTest(username=username, email=email), self.assertRaises(Exception) as context:
                register(RegisterDTO(username=username, email=email, password="integration-test-password"), self.db)
            self.assertEqual(getattr(context.exception, "status_code", None), 409)

    def test_foreign_key_rejects_course_with_nonexistent_author(self):
        self.db.add(Course(
            title=f"integration_test_orphan_{self.tag}",
            description="Must fail FK validation",
            language=ProgrammingLanguages.PYTHON,
            difficulty=1,
            author_id=-999_999_999,
            status=CourseStatus.DRAFT,
        ))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.assertEqual(
            self.db.scalar(select(func.count(Course.id)).where(Course.title == f"integration_test_orphan_{self.tag}")),
            0,
        )


class MySQLCourseAndHierarchyTests(MySQLIntegrationCase):
    def test_course_crud_owner_filter_and_status_persistence(self):
        request = AddUpdateCourseDTO(
            title=f"integration_test_course_{self.tag}",
            description="Course CRUD integration coverage",
            language=ProgrammingLanguages.PYTHON,
            difficulty=1,
        )
        course = CourseService.add_course(self.db, self.owner, request)
        self.assertEqual(course.status, CourseStatus.DRAFT)
        self.assertEqual(CourseService.get_course(self.db, course.id).author_id, self.owner.id)
        self.assertIn(course.id, [row.id for row in CourseService.get_courses(self.db, user=self.owner, my_courses=True)])

        other = self.create_user()
        self.assertEqual(CourseService.update_course(self.db, course, other, request), "forbidden")
        updated = AddUpdateCourseDTO(
            title=f"integration_test_updated_{self.tag}",
            description="Updated by the recorded owner",
            language=ProgrammingLanguages.CSHARP,
            difficulty=2,
        )
        result = CourseService.update_course(self.db, course, self.owner, updated)
        self.assertEqual(result.title, updated.title)
        self.assertEqual(result.language, ProgrammingLanguages.CSHARP)
        self.assertEqual(result.status, CourseStatus.DRAFT)

    def test_full_course_hierarchy_order_nullable_and_json_fields(self):
        course = self.create_course()
        lesson_two = LessonService.add_lesson(
            self.db,
            AddUpdateLessonDTO(course_id=course.id, title=f"integration_test_lesson_2_{self.tag}", description="Second lesson", order=2),
            course,
        )
        lesson_one = LessonService.add_lesson(
            self.db,
            AddUpdateLessonDTO(course_id=course.id, title=f"integration_test_lesson_1_{self.tag}", description="First lesson", order=1),
            course,
        )
        self.assertEqual([x.order for x in LessonService.get_course_lessons(self.db, course.id)], [1, 2])

        lecture = LectureService.add_lecture(
            AddUpdateLectureDTO(lesson_id=lesson_one.id, title=f"integration_test_lecture_{self.tag}", explanation="Stored lecture explanation", code_example=None, order=1),
            self.db,
        )
        self.assertIsNone(lecture.code_example)
        task = TaskService.add_task(
            self.db,
            AddUpdateTaskDTO(lesson_id=lesson_one.id, title=f"integration_test_task_{self.tag}", description="Stored task description", instructions="Stored task instructions", starter_code="", order=1),
        )
        level_data = {"entities": [{"Id": 1, "Type": "Player", "X": 0, "Y": 0}, {"Id": 2, "Type": "Exit", "X": 4, "Y": 4}], "mechanics": {"WallCollision": True, "ExitRequiresAllItems": True}}
        level = GameLevelService.create_level(
            self.db,
            GameLevelCreateDTO(task_id=task.id, width=5, height=5, entities=level_data["entities"], mechanics=level_data["mechanics"]),
        )
        self.db.expire_all()
        self.assertEqual(lecture.lesson_id, lesson_one.id)
        self.assertEqual(task.lesson_id, lesson_one.id)
        self.assertEqual(level.task_id, task.id)
        self.assertEqual(level.entities, level_data["entities"])
        self.assertEqual(level.mechanics, level_data["mechanics"])
        self.assertEqual(LessonService.get_lesson_by_id(self.db, lesson_two.id).order, 2)

    def test_game_level_task_uniqueness_and_missing_parent_fk(self):
        course = self.create_course()
        lesson = self.create_lesson(course)
        task = self.create_task(lesson)
        level = GameLevel(task_id=task.id, width=5, height=5, entities=[], mechanics={})
        self.db.add(level)
        self.db.commit()
        self.db.add(GameLevel(task_id=task.id, width=5, height=5, entities=[], mechanics={}))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.assertEqual(self.db.scalar(select(func.count(GameLevel.id)).where(GameLevel.task_id == task.id)), 1)

        self.db.add(Lesson(course_id=-999_999_999, title=f"integration_test_orphan_lesson_{self.tag}", description="orphan", order=1))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()

    def test_course_delete_cascades_only_its_owned_content_without_history(self):
        course = self.create_course()
        lesson = self.create_lesson(course)
        lecture = Lecture(
            lesson_id=lesson.id,
            title=f"integration_test_delete_lecture_{self.tag}",
            explanation="Lecture belonging to this test course",
            code_example=None,
            order=1,
        )
        task = self.create_task(lesson)
        self.db.add(lecture)
        self.db.add(GameLevel(task_id=task.id, width=5, height=5, entities=[], mechanics={}))
        self.db.commit()
        ids = (course.id, lesson.id, lecture.id, task.id)

        result = CourseService.delete_course(self.db, course, self.owner)
        self.assertEqual(result.id, ids[0])
        self.db.expire_all()
        self.assertIsNone(self.db.get(Course, ids[0]))
        for model, row_id in ((Lesson, ids[1]), (Lecture, ids[2]), (LessonTask, ids[3])):
            self.assertIsNone(self.db.get(model, row_id))
        self.assertEqual(self.db.scalar(select(func.count(GameLevel.id)).where(GameLevel.task_id == ids[3])), 0)

    def test_course_delete_is_blocked_by_lesson_progress(self):
        course = self.create_course()
        lesson = self.create_lesson(course)
        progress = LessonProgressService.start_lesson(self.owner.id, lesson.id, self.db)
        result = CourseService.delete_course(self.db, course, self.owner)
        self.assertEqual(result, "has_learning_history")
        self.assertIsNotNone(self.db.get(Course, course.id))
        self.assertIsNotNone(self.db.get(LessonProgress, progress.id))

    def test_course_delete_is_blocked_by_ai_conversation_history(self):
        course = self.create_course()
        lesson = self.create_lesson(course)
        task = self.create_task(lesson)
        conversation = get_or_create_conversation(self.owner.id, self.db, task.id)
        result = CourseService.delete_course(self.db, course, self.owner)
        self.assertEqual(result, "has_learning_history")
        self.assertIsNotNone(self.db.get(Course, course.id))
        self.assertIsNotNone(self.db.get(AIConversation, conversation.id))


class MySQLModerationAndProgressTests(MySQLIntegrationCase):
    def test_supported_moderation_transitions_and_self_review_guard(self):
        course = self.create_course()
        moderator = self.create_user(UserRole.MODERATOR)
        self.assertEqual(CourseService.submit_course_for_review(self.db, course, self.owner).status, CourseStatus.PENDING_REVIEW)
        self.assertEqual(CourseService.review_course(self.db, course, moderator, approve=True).status, CourseStatus.PUBLISHED)
        self.assertEqual(CourseService.archive_course(self.db, course).status, CourseStatus.ARCHIVED)

        rejected = self.create_course()
        CourseService.submit_course_for_review(self.db, rejected, self.owner)
        self.assertEqual(CourseService.review_course(self.db, rejected, moderator, approve=False).status, CourseStatus.REJECTED)
        self.assertEqual(CourseService.reset_rejected_course(self.db, rejected, self.owner).status, CourseStatus.DRAFT)
        self.assertEqual(CourseService.archive_course(self.db, rejected), "invalid_transition")

        self_review_course = self.create_course(CourseStatus.PENDING_REVIEW, moderator)
        self.assertEqual(CourseService.review_course(self.db, self_review_course, moderator, approve=True), "self_moderation_forbidden")
        admin = self.create_user(UserRole.ADMIN)
        admin_course = self.create_course(CourseStatus.PENDING_REVIEW, admin)
        self.assertEqual(CourseService.review_course(self.db, admin_course, admin, approve=True).status, CourseStatus.PUBLISHED)

    def test_progress_is_idempotent_completes_and_calculates_course_percentage(self):
        course = self.create_course(CourseStatus.PUBLISHED)
        lesson = self.create_lesson(course)
        first = LessonProgressService.start_lesson(self.owner.id, lesson.id, self.db)
        again = LessonProgressService.start_lesson(self.owner.id, lesson.id, self.db)
        self.assertEqual(first.id, again.id)
        completed = LessonProgressService.complete_lesson(self.owner.id, lesson.id, self.db)
        self.assertTrue(completed.is_completed)
        self.assertIsNotNone(completed.completed_at)
        self.assertEqual(LessonProgressService.get_lesson_progress(self.owner.id, lesson.id, self.db).id, completed.id)
        self.assertEqual(CourseService.get_course_progress(self.db, course.id, self.owner.id)["percentage"], 100)

        self.db.add(LessonProgress(user_id=self.owner.id, lesson_id=lesson.id, is_completed=False))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.assertEqual(self.db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == self.owner.id, LessonProgress.lesson_id == lesson.id)), 1)


class MySQLAIPersistenceAndTransactionTests(MySQLIntegrationCase):
    def test_conversation_messages_and_history_persist_without_provider_calls(self):
        course = self.create_course()
        lesson = self.create_lesson(course)
        task = self.create_task(lesson)
        conversation = get_or_create_conversation(self.owner.id, self.db, task.id)
        same = get_or_create_conversation(self.owner.id, self.db, task.id)
        self.assertEqual(conversation.id, same.id)
        add_message(conversation.id, AIRoles.USER, f"integration_test_message_{self.tag}", self.db)
        add_message(conversation.id, AIRoles.ASSISTANT, "Stored response; no provider call", self.db)
        history = get_conversation_history(conversation.id, self.db)
        self.assertIn(f"integration_test_message_{self.tag}", history)
        self.assertIn("assistant: Stored response", history)

        self.db.delete(self.db.get(AIConversation, conversation.id))
        self.db.commit()
        self.assertEqual(self.db.scalar(select(func.count(AIMessage.id)).where(AIMessage.conversation_id == conversation.id)), 0)

    def test_generated_course_failure_rolls_back_all_owned_rows(self):
        draft = GeneratedCourseDTO.model_validate({
            "title": f"integration_test_generated_{self.tag}",
            "description": "A transaction rollback integration draft",
            "language": "Python",
            "difficulty": 1,
            "lessons": [{
                "title": "Lesson", "description": "Description", "learning_goal": "Goal", "order": 1,
                "lectures": [{"title": "Lecture", "explanation": "Long enough explanation for model validation.", "code_example": None, "order": 1}],
                "tasks": [{"title": "Task", "description": "Long enough description for generated task.", "instructions": "Complete this task.", "starter_code": "", "order": 1, "game_level": None}],
            }],
        })

        def fail_task_flush(session, _flush_context, _instances):
            if any(isinstance(row, LessonTask) for row in session.new):
                raise RuntimeError("integration_test_forced_child_failure")

        event.listen(self.db, "before_flush", fail_task_flush)
        try:
            with patch.object(CourseAuthoringService.logger, "exception"):
                with self.assertRaisesRegex(RuntimeError, "integration_test_forced_child_failure"):
                    CourseAuthoringService.submit_generated_course(self.db, self.owner, draft)
        finally:
            event.remove(self.db, "before_flush", fail_task_flush)
        self.assertEqual(self.db.scalar(select(func.count(Course.id)).where(Course.title == draft.title)), 0)
        self.assertEqual(self.db.scalar(select(func.count(Lesson.id)).where(Lesson.course_id == self.db.scalar(select(Course.id).where(Course.title == draft.title)))), 0)


if __name__ == "__main__":
    unittest.main()
