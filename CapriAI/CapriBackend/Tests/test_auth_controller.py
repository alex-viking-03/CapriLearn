import os
import sys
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
