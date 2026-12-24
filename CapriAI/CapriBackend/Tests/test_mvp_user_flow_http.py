import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

_original_secret = os.environ.get("CAPRI_JWT_SECRET")
os.environ["CAPRI_JWT_SECRET"] = "mvp-http-test-secret-with-at-least-32-bytes"

from Database import Base, get_db
from Enums.UserRole import UserRole
from DTOs.ModelDTOs.UserDTO import ChangeUserRoleDTO
from Models.AIConversation import AIConversation
from Models.AIMessage import AIMessage
from Models.Course import Course
from Models.GameLevel import GameLevel
from Models.Lecture import Lecture
from Models.Lesson import Lesson
from Models.LessonProgress import LessonProgress
from Models.LessonTask import LessonTask
from Models.User import User
from main import app


class MvpUserFlowHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(
            cls.engine,
            tables=[
                User.__table__, Course.__table__, Lesson.__table__, Lecture.__table__,
                LessonTask.__table__, GameLevel.__table__, LessonProgress.__table__,
                AIConversation.__table__, AIMessage.__table__,
            ],
        )

        def override_db():
            with Session(cls.engine) as db:
                yield db

        app.dependency_overrides[get_db] = override_db

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(get_db, None)
        cls.engine.dispose()
        if _original_secret is None:
            os.environ.pop("CAPRI_JWT_SECRET", None)
        else:
            os.environ["CAPRI_JWT_SECRET"] = _original_secret

    def setUp(self):
        os.environ["CAPRI_JWT_SECRET"] = "mvp-http-test-secret-with-at-least-32-bytes"
        with Session(self.engine) as db:
            for model in (AIMessage, AIConversation, LessonProgress, GameLevel, LessonTask, Lecture, Lesson, Course, User):
                db.query(model).delete()
            db.commit()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def register(self, username):
        response = self.client.post(
            "/api/auth/register",
            json={
                "username": username,
                "email": f"{username}@example.test",
                "password": "valid-test-password",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertTrue(payload["access_token"])
        self.assertEqual(payload["token_type"], "bearer")
        return payload

    @staticmethod
    def headers(user):
        return {"Authorization": f"Bearer {user['access_token']}"}

    def set_role(self, user_id, role):
        with Session(self.engine) as db:
            user = db.get(User, user_id)
            user.role = role
            db.commit()

    def test_student_course_game_capri_progress_moderator_and_admin_flow(self):
        self.register("mvp_bootstrap_admin")
        student = self.register("mvp_student")
        moderator = self.register("mvp_moderator")
        admin = self.register("mvp_admin")
        self.set_role(moderator["id"], UserRole.MODERATOR)
        self.set_role(admin["id"], UserRole.ADMIN)

        student_headers = self.headers(student)
        moderator_headers = self.headers(moderator)
        admin_headers = self.headers(admin)

        course_response = self.client.post(
            "/api/courses",
            headers=student_headers,
            json={"title": "MVP flow course", "description": "Flow test", "language": "Python", "difficulty": 1},
        )
        self.assertEqual(course_response.status_code, 200, course_response.text)
        course_id = course_response.json()["id"]

        lesson_response = self.client.post(
            "/api/lessons/",
            headers=student_headers,
            json={"course_id": course_id, "title": "Lesson", "description": "Lesson content", "order": 1},
        )
        self.assertEqual(lesson_response.status_code, 200, lesson_response.text)
        lesson_id = lesson_response.json()["id"]

        lecture_response = self.client.post(
            "/api/lecture/",
            headers=student_headers,
            json={"lesson_id": lesson_id, "title": "Lecture", "explanation": "Read this", "code_example": None, "order": 1},
        )
        self.assertEqual(lecture_response.status_code, 200, lecture_response.text)

        task_response = self.client.post(
            "/api/tasks/",
            headers=student_headers,
            json={"lesson_id": lesson_id, "title": "Move", "description": "Reach exit", "instructions": "Move right", "starter_code": "", "order": 1, "game_level_is_required": True},
        )
        self.assertEqual(task_response.status_code, 200, task_response.text)
        self.assertTrue(task_response.json()["game_level_is_required"])
        task_id = task_response.json()["id"]

        level_response = self.client.post(
            "/api/game-levels/",
            headers=student_headers,
            json={
                "task_id": task_id,
                "width": 2,
                "height": 1,
                "entities": [{"id": 1, "type": "Player", "x": 0, "y": 0}, {"id": 2, "type": "Exit", "x": 1, "y": 0}],
                "mechanics": {"CollectItems": True, "ExitRequiresAllItems": True, "WallCollision": True},
            },
        )
        self.assertEqual(level_response.status_code, 200, level_response.text)

        ordinary_task_response = self.client.post(
            "/api/tasks/",
            headers=student_headers,
            json={
                "lesson_id": lesson_id,
                "title": "Print city details",
                "description": "Print the city and temperature.",
                "instructions": "Print both requested values.",
                "starter_code": "",
                "order": 2,
                "game_level_is_required": False,
            },
        )
        self.assertEqual(ordinary_task_response.status_code, 200, ordinary_task_response.text)
        self.assertFalse(ordinary_task_response.json()["game_level_is_required"])
        ordinary_task_id = ordinary_task_response.json()["id"]

        self.assertEqual(self.client.post(f"/api/courses/{course_id}/submit-for-review", headers=student_headers).status_code, 200)
        self.assertEqual(self.client.get("/api/courses/moderation/queue", headers=student_headers).status_code, 403)
        queue = self.client.get("/api/courses/moderation/queue", headers=moderator_headers)
        self.assertEqual(queue.status_code, 200, queue.text)
        self.assertIn(course_id, [item["id"] for item in queue.json()])
        self.assertEqual(self.client.post(f"/api/courses/{course_id}/moderation/approve", headers=moderator_headers).status_code, 200)

        public_course = self.client.get(f"/api/courses/{course_id}")
        self.assertEqual(public_course.status_code, 200, public_course.text)
        self.assertEqual(public_course.json()["status"], "Published")
        self.assertEqual(self.client.get(f"/api/lessons/course/{course_id}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/lecture/{lesson_id}/lesson_lecture").status_code, 200)
        self.assertEqual(self.client.get(f"/api/tasks/{lesson_id}/tasks").status_code, 200)
        self.assertEqual(self.client.get(f"/api/game-levels/task/{task_id}").status_code, 200)

        second_course = self.client.post(
            "/api/courses",
            headers=student_headers,
            json={"title": "CSharp Basics", "description": "Second filter fixture", "language": "C#", "difficulty": 2},
        )
        self.assertEqual(second_course.status_code, 200, second_course.text)
        second_course_id = second_course.json()["id"]
        self.assertEqual(self.client.post(f"/api/courses/{second_course_id}/submit-for-review", headers=student_headers).status_code, 200)
        self.assertEqual(self.client.post(f"/api/courses/{second_course_id}/moderation/approve", headers=moderator_headers).status_code, 200)

        search_filter = self.client.get("/api/courses?search=MVP", headers=student_headers)
        language_filter = self.client.get("/api/courses?language=C%23", headers=student_headers)
        difficulty_filter = self.client.get("/api/courses?difficulty=2", headers=student_headers)
        combined_filter = self.client.get("/api/courses?search=MVP&language=Python&difficulty=1", headers=student_headers)
        self.assertEqual([item["id"] for item in search_filter.json()], [course_id])
        self.assertEqual([item["id"] for item in language_filter.json()], [second_course_id])
        self.assertEqual([item["id"] for item in difficulty_filter.json()], [second_course_id])
        self.assertEqual([item["id"] for item in combined_filter.json()], [course_id])

        with (
            patch("Services.CodeReviewAIService.request_capri_text", return_value='{"verdict":"PASS","explanation":"Looks correct","violations":[]}'),
            patch("Services.CapriConversationService.send_message_to_capri", return_value="Good work"),
        ):
            submission = self.client.post(
                "/api/capri/submit",
                headers=student_headers,
                json={
                    "task_id": task_id,
                    "content": "move('right')",
                    "game_result": {"is_success": True, "status": "Completed", "output": "", "stderr": "", "error_message": None},
                },
            )
        self.assertEqual(submission.status_code, 200, submission.text)
        self.assertEqual(submission.json()["verdict"], "Pass")
        self.assertEqual(submission.json()["response"], "Good work")

        with (
            patch("Services.CodeReviewAIService.request_capri_text", return_value='{"verdict":"PASS","explanation":"Вывод соответствует условию","violations":[]}'),
            patch("Services.CapriConversationService.send_message_to_capri", return_value="Результат получен"),
        ):
            plain_review = self.client.post(
                "/api/capri/submit",
                headers=student_headers,
                json={
                    "task_id": ordinary_task_id,
                    "content": 'print("Город:", "Москва")\nprint("Температура:", 21)',
                    "execution_result": {
                        "stdout": "Город: Москва\nТемпература: 21\n",
                        "stderr": "",
                        "exit_code": 0,
                        "timed_out": False,
                        "error_message": None,
                    },
                },
            )
        self.assertEqual(plain_review.status_code, 200, plain_review.text)
        self.assertEqual(plain_review.json()["verdict"], "Pass")

        with patch("Services.CapriConversationService.send_message_to_capri", return_value="Исправь ошибку"):
            failed_plain_review = self.client.post(
                "/api/capri/submit",
                headers=student_headers,
                json={
                    "task_id": ordinary_task_id,
                    "content": 'print("before error")\nraise RuntimeError("failed")',
                    "execution_result": {
                        "stdout": "before error\n",
                        "stderr": "RuntimeError: failed",
                        "exit_code": 1,
                        "timed_out": False,
                        "error_message": None,
                    },
                },
            )
        self.assertEqual(failed_plain_review.status_code, 200, failed_plain_review.text)
        self.assertEqual(failed_plain_review.json()["verdict"], "Fail")

        before_start = self.client.get("/api/courses/me/progress", headers=student_headers)
        self.assertEqual(before_start.status_code, 200, before_start.text)
        first_course_progress = next(item for item in before_start.json() if item["course_id"] == course_id)
        self.assertFalse(first_course_progress["has_progress"])

        self.assertEqual(self.client.post(f"/api/lesson-progress/{lesson_id}/start", headers=student_headers).status_code, 200)
        in_progress = self.client.get("/api/courses/me/progress", headers=student_headers)
        self.assertEqual(in_progress.status_code, 200, in_progress.text)
        started_course = next(item for item in in_progress.json() if item["course_id"] == course_id)
        self.assertTrue(started_course["has_progress"])
        self.assertEqual(started_course["percentage"], 0)

        completed = self.client.post(f"/api/lesson-progress/{lesson_id}/complete", headers=student_headers)
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertTrue(completed.json()["is_completed"])
        after_completion = self.client.get("/api/courses/me/progress", headers=student_headers)
        completed_course = next(item for item in after_completion.json() if item["course_id"] == course_id)
        self.assertTrue(completed_course["has_progress"])
        self.assertEqual(completed_course["percentage"], 100)

        self.assertEqual(self.client.put(f"/api/admin/users/{student['id']}/role", headers=student_headers, json={"role": "Moderator"}).status_code, 403)
        self.assertEqual(self.client.put(f"/api/admin/users/{student['id']}/role", headers=moderator_headers, json={"role": "Moderator"}).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/users", headers=student_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/users", headers=moderator_headers).status_code, 403)
        users = self.client.get("/api/admin/users", headers=admin_headers)
        self.assertEqual(users.status_code, 200, users.text)
        self.assertIn(student["id"], [item["id"] for item in users.json()])
        role_change = self.client.put(
            f"/api/admin/users/{student['id']}/role",
            headers=admin_headers,
            json={"role": "Moderator"},
        )
        self.assertEqual(role_change.status_code, 200, role_change.text)
        self.assertEqual(role_change.json()["role"], "Moderator")

        # Accept enum names as well as the existing title-case WPF/API values.
        assigned_admin = self.client.put(
            f"/api/admin/users/{moderator['id']}/role",
            headers=admin_headers,
            json={"role": "ADMIN"},
        )
        self.assertEqual(assigned_admin.status_code, 200, assigned_admin.text)
        self.assertEqual(assigned_admin.json()["role"], "Admin")
        assigned_student = self.client.put(
            f"/api/admin/users/{moderator['id']}/role",
            headers=admin_headers,
            json={"role": "student"},
        )
        self.assertEqual(assigned_student.status_code, 200, assigned_student.text)
        self.assertEqual(assigned_student.json()["role"], "Student")
        invalid_role = self.client.put(
            f"/api/admin/users/{moderator['id']}/role",
            headers=admin_headers,
            json={"role": "OWNER"},
        )
        self.assertEqual(invalid_role.status_code, 422)
        with Session(self.engine) as db:
            stored_role = db.scalar(
                text("SELECT role FROM users WHERE id = :user_id"),
                {"user_id": moderator["id"]},
            )
        self.assertEqual(stored_role, "Student")

        relogin = self.client.post(
            "/api/auth/login",
            json={"email": "mvp_student@example.test", "password": "valid-test-password"},
        )
        self.assertEqual(relogin.status_code, 200, relogin.text)
        saved_progress = self.client.get(
            f"/api/lesson-progress/{lesson_id}",
            headers=self.headers(relogin.json()),
        )
        self.assertEqual(saved_progress.status_code, 200, saved_progress.text)
        self.assertTrue(saved_progress.json()["is_completed"])
        saved_course_progress = self.client.get(
            "/api/courses/me/progress",
            headers=self.headers(relogin.json()),
        )
        self.assertEqual(saved_course_progress.status_code, 200, saved_course_progress.text)
        saved_course = next(item for item in saved_course_progress.json() if item["course_id"] == course_id)
        self.assertTrue(saved_course["has_progress"])
        self.assertEqual(saved_course["percentage"], 100)

        self.assertEqual(self.client.get("/api/courses/99999999").status_code, 404)
        self.assertEqual(self.client.post("/api/capri/submit", headers=student_headers, json={"task_id": 0, "content": "x"}).status_code, 422)
        with patch("Controllers.CapriController.process_capri_message", side_effect=RuntimeError("forced test failure")):
            with TestClient(app, raise_server_exceptions=False) as error_client:
                server_error = error_client.post(
                    "/api/capri/message",
                    headers=student_headers,
                    json={"content": "hello"},
                )
        self.assertEqual(server_error.status_code, 500)

    def test_role_enum_and_orm_use_the_same_database_values(self):
        self.assertEqual(
            User.__table__.c.role.type.enums,
            [role.value for role in UserRole],
        )
        self.assertEqual(
            [role.value for role in UserRole],
            ["Admin", "Moderator", "Student"],
        )
        self.assertEqual(ChangeUserRoleDTO(role="MODERATOR").role, UserRole.MODERATOR)
        self.assertEqual(ChangeUserRoleDTO(role="Student").role, UserRole.STUDENT)
        with self.assertRaises(ValueError):
            ChangeUserRoleDTO(role="OWNER")

    def test_manual_task_crud_requires_game_level_flag_and_preserves_order(self):
        author = self.register("manual_task_author")
        headers = self.headers(author)
        course = self.client.post(
            "/api/courses",
            headers=headers,
            json={"title": "Manual tasks", "description": "Task CRUD contract", "language": "Python", "difficulty": 1},
        )
        self.assertEqual(course.status_code, 200, course.text)
        lesson = self.client.post(
            "/api/lessons/",
            headers=headers,
            json={"course_id": course.json()["id"], "title": "Lesson", "description": "Task lesson", "order": 1},
        )
        self.assertEqual(lesson.status_code, 200, lesson.text)
        lesson_id = lesson.json()["id"]

        request_without_game_flag = {
            "lesson_id": lesson_id,
            "title": "First task",
            "description": "Print a value.",
            "instructions": "Print hello.",
            "starter_code": "",
            "order": 1,
        }
        missing_field = self.client.post("/api/tasks/", headers=headers, json=request_without_game_flag)
        self.assertEqual(missing_field.status_code, 422)
        self.assertIn("game_level_is_required", str(missing_field.json()["detail"]))

        first = self.client.post(
            "/api/tasks/",
            headers=headers,
            json={**request_without_game_flag, "game_level_is_required": False},
        )
        second = self.client.post(
            "/api/tasks/",
            headers=headers,
            json={
                **request_without_game_flag,
                "title": "Second task",
                "order": 2,
                "game_level_is_required": True,
            },
        )
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        first_id = first.json()["id"]
        second_id = second.json()["id"]
        self.assertFalse(first.json()["game_level_is_required"])
        self.assertTrue(second.json()["game_level_is_required"])

        reloaded = self.client.get(f"/api/tasks/{first_id}", headers=headers)
        self.assertEqual(reloaded.status_code, 200, reloaded.text)
        self.assertEqual(reloaded.json()["title"], "First task")

        updated = self.client.put(
            f"/api/tasks/{first_id}/update",
            headers=headers,
            json={
                "lesson_id": lesson_id,
                "title": "First task edited",
                "description": "Updated description.",
                "instructions": "Print the updated value.",
                "starter_code": "print('hello')",
                "order": 3,
                "game_level_is_required": False,
            },
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        listed = self.client.get(f"/api/tasks/{lesson_id}/tasks", headers=headers)
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(
            [(task["id"], task["order"]) for task in listed.json()],
            [(second_id, 2), (first_id, 3)],
        )
        self.assertEqual(listed.json()[1]["title"], "First task edited")

        deleted = self.client.delete(f"/api/tasks/{second_id}/delete", headers=headers)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        remaining = self.client.get(f"/api/tasks/{lesson_id}/tasks", headers=headers)
        self.assertEqual([task["id"] for task in remaining.json()], [first_id])


if __name__ == "__main__":
    unittest.main()
