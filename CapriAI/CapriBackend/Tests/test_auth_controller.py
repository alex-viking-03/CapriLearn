import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from Controllers.AuthController import login, register
from DTOs.ModelDTOs.UserDTO import LogInDTO, RegisterDTO
from Database import Base
from Enums.UserRole import UserRole
from Models.User import User
from Security.PasswordHasher import verify_password
from Security.TokenService import decode_access_token
from Services import AuthService


class AuthControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_secret = os.environ.get("CAPRI_JWT_SECRET")
        os.environ["CAPRI_JWT_SECRET"] = "unit-test-secret-with-at-least-32-bytes-long"
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine, tables=[User.__table__])

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()
        if cls.original_secret is None:
            os.environ.pop("CAPRI_JWT_SECRET", None)
        else:
            os.environ["CAPRI_JWT_SECRET"] = cls.original_secret

    def setUp(self):
        self.db = Session(self.engine)
        self.db.query(User).delete()
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _register(self, username="student", email="student@example.test", password="correct-password"):
        return register(
            RegisterDTO(username=username, email=email, password=password),
            self.db,
        )

    def test_registration_returns_token_and_user_and_keeps_password_hashing(self):
        response = self._register()

        self.assertEqual(response.role, UserRole.ADMIN)
        self.assertEqual(response.token_type, "bearer")
        self.assertEqual(decode_access_token(response.access_token), response.id)
        self.assertEqual(response.email, "student@example.test")
        self.assertFalse(hasattr(response, "password_hash"))
        payload = response.model_dump()
        self.assertIn("id", payload)
        self.assertIn("access_token", payload)
        self.assertIn("token_type", payload)
        self.assertNotIn("user", payload)

        user = self.db.get(User, response.id)
        self.assertTrue(verify_password("correct-password", user.password_hash))

    def test_only_first_registration_is_admin(self):
        first = self._register()
        second = self._register("second", "second@example.test")
        third = self._register("third", "third@example.test")

        self.assertEqual(first.role, UserRole.ADMIN)
        self.assertEqual(second.role, UserRole.STUDENT)
        self.assertEqual(third.role, UserRole.STUDENT)

    def test_registration_rejects_client_supplied_role(self):
        with self.assertRaises(ValueError):
            RegisterDTO(
                username="admin-request",
                email="admin-request@example.test",
                password="correct-password",
                role="Admin",
            )

    def test_concurrent_registration_creates_exactly_one_admin(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            engine = create_engine(
                f"sqlite:///{temp_dir}/registration-race.db",
                connect_args={"check_same_thread": False},
            )
            Base.metadata.create_all(engine, tables=[User.__table__])

            def register(index):
                with Session(engine) as db:
                    return AuthService.register_user(
                        RegisterDTO(
                            username=f"race-{index}",
                            email=f"race-{index}@example.test",
                            password="correct-password",
                        ),
                        db,
                    ).role

            with ThreadPoolExecutor(max_workers=2) as executor:
                roles = list(executor.map(register, (1, 2)))
            with Session(engine) as db:
                stored_roles = db.query(User.role).all()
            engine.dispose()

        self.assertEqual(roles.count(UserRole.ADMIN), 1)
        self.assertEqual(roles.count(UserRole.STUDENT), 1)
        self.assertEqual(sum(role == UserRole.ADMIN for (role,) in stored_roles), 1)

    def test_login_returns_token_for_valid_credentials(self):
        registered = self._register()

        response = login(LogInDTO(email="student@example.test", password="correct-password"), self.db)

        self.assertEqual(response.token_type, "bearer")
        self.assertEqual(response.id, registered.id)
        self.assertEqual(decode_access_token(response.access_token), registered.id)

    def test_login_rejects_unknown_email_and_wrong_password(self):
        self._register()

        for request in (
            LogInDTO(email="missing@example.test", password="correct-password"),
            LogInDTO(email="student@example.test", password="wrong-password"),
        ):
            with self.subTest(email=request.email, password=request.password):
                with self.assertRaises(HTTPException) as context:
                    login(request, self.db)
                self.assertEqual(context.exception.status_code, 401)

    def test_registration_rejects_duplicate_email_and_username(self):
        self._register()

        with self.assertRaises(HTTPException) as duplicate_email:
            self._register(username="another", email="student@example.test")
        self.assertEqual(duplicate_email.exception.status_code, 409)

        with self.assertRaises(HTTPException) as duplicate_username:
            self._register(username="student", email="another@example.test")
        self.assertEqual(duplicate_username.exception.status_code, 409)

    def test_registration_unique_constraint_race_returns_conflict_instead_of_server_error(self):
        existing = self._register()
        with (
            patch.object(AuthService, "get_user_by_email", side_effect=[None, existing]),
            patch.object(AuthService, "get_user_by_username", return_value=None),
        ):
            with self.assertRaises(HTTPException) as context:
                register(
                    RegisterDTO(username="another", email=existing.email, password="correct-password"),
                    self.db,
                )
        self.assertEqual(context.exception.status_code, 409)
        self.assertIn("email", context.exception.detail)


if __name__ == "__main__":
    unittest.main()
