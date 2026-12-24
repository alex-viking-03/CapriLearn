import os
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

_original_secret = os.environ.get("CAPRI_JWT_SECRET")
os.environ["CAPRI_JWT_SECRET"] = "unit-test-secret-with-at-least-32-bytes-long"

from Database import Base, get_db
from Enums.UserRole import UserRole
from Models.AIMessage import AIMessage  # Register SQLAlchemy relationship targets.
from Models.GameLevel import GameLevel  # Register SQLAlchemy relationship targets.
from Models.User import User
from main import app


class AuthHttpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine, tables=[User.__table__])

        def override_db():
            with Session(cls.engine) as db:
                yield db

        cls.override_db = override_db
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
        with Session(self.engine) as db:
            db.query(User).delete()
            db.commit()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def register(self):
        return self.client.post(
            "/api/auth/register",
            json={"username": "http-user", "email": "http@example.test", "password": "correct-password"},
        )

    def test_register_login_and_profile_work_over_http(self):
        registered = self.register()
        self.assertEqual(registered.status_code, 200)
        payload = registered.json()
        self.assertEqual(payload["role"], "Admin")
        self.assertEqual(payload["token_type"], "bearer")
        self.assertIn("access_token", payload)
        self.assertNotIn("password_hash", payload)

        login = self.client.post(
            "/api/auth/login",
            json={"email": "http@example.test", "password": "correct-password"},
        )
        self.assertEqual(login.status_code, 200)
        profile = self.client.get(
            "/api/users/me",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["email"], "http@example.test")

    def test_later_registration_is_student_and_cannot_supply_admin_role(self):
        self.assertEqual(self.register().json()["role"], "Admin")
        second = self.client.post(
            "/api/auth/register",
            json={
                "username": "second-user",
                "email": "second@example.test",
                "password": "correct-password",
            },
        )
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()["role"], "Student")

        role_attempt = self.client.post(
            "/api/auth/register",
            json={
                "username": "role-attempt",
                "email": "role-attempt@example.test",
                "password": "correct-password",
                "role": "Admin",
            },
        )
        self.assertEqual(role_attempt.status_code, 422)

    def test_protected_profile_rejects_missing_and_invalid_bearer(self):
        self.assertEqual(self.client.get("/api/users/me").status_code, 401)
        self.assertEqual(
            self.client.get("/api/users/me", headers={"Authorization": "Bearer invalid"}).status_code,
            401,
        )

    def test_role_is_checked_from_database_for_each_request(self):
        self.register()  # The first account is now the bootstrap administrator.
        response = self.client.post(
            "/api/auth/register",
            json={
                "username": "role-check-student",
                "email": "role-check-student@example.test",
                "password": "correct-password",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        endpoint = "/api/capri/settings"
        payload = {"is_visible": True, "animations_enabled": True}

        self.assertEqual(self.client.patch(endpoint, headers=headers, json=payload).status_code, 403)
        with Session(self.engine) as db:
            user = db.query(User).filter_by(email="role-check-student@example.test").one()
            user.role = UserRole.ADMIN
            db.commit()
        self.assertEqual(self.client.patch(endpoint, headers=headers, json=payload).status_code, 200)


if __name__ == "__main__":
    unittest.main()
