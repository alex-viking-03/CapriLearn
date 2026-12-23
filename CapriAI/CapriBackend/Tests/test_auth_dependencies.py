import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from Database import Base
from Dependencies.Auth import get_current_user, get_optional_current_user, require_roles
from Enums.UserRole import UserRole
from Models.User import User
from Security.TokenService import ALGORITHM, create_access_token


class AuthDependencyTests(unittest.TestCase):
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
        self.user = User(
            username="auth-user",
            email="auth@example.test",
            password_hash="unused-test-hash",
            role=UserRole.STUDENT,
            is_active=True,
        )
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        self.db.close()

    @staticmethod
    def credentials(token):
        return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    def test_current_user_accepts_valid_bearer_token(self):
        user = get_current_user(self.credentials(create_access_token(self.user.id)), self.db)
        self.assertEqual(user.id, self.user.id)

    def test_current_user_rejects_missing_or_invalid_token(self):
        for credentials in (None, self.credentials("not-a-jwt")):
            with self.subTest(credentials=credentials), self.assertRaises(HTTPException) as context:
                get_current_user(credentials, self.db)
            self.assertEqual(context.exception.status_code, 401)

    def test_current_user_rejects_expired_token(self):
        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {"sub": str(self.user.id), "iat": now - timedelta(minutes=2), "exp": now - timedelta(minutes=1)},
            os.environ["CAPRI_JWT_SECRET"],
            algorithm=ALGORITHM,
        )
        with self.assertRaises(HTTPException) as context:
            get_current_user(self.credentials(token), self.db)
        self.assertEqual(context.exception.status_code, 401)

    def test_current_user_rejects_inactive_user(self):
        self.user.is_active = False
        self.db.commit()
        with self.assertRaises(HTTPException) as context:
            get_current_user(self.credentials(create_access_token(self.user.id)), self.db)
        self.assertEqual(context.exception.status_code, 401)

    def test_optional_user_is_anonymous_without_credentials(self):
        self.assertIsNone(get_optional_current_user(None, self.db))

    def test_role_dependency_allows_and_denies_actual_roles(self):
        student_guard = require_roles(UserRole.STUDENT)
        self.assertIs(student_guard(self.user), self.user)

        admin_guard = require_roles(UserRole.ADMIN)
        with self.assertRaises(HTTPException) as context:
            admin_guard(self.user)
        self.assertEqual(context.exception.status_code, 403)

        self.user.role = UserRole.MODERATOR
        self.assertIs(require_roles(UserRole.MODERATOR)(self.user), self.user)
        self.user.role = UserRole.ADMIN
        self.assertIs(require_roles(UserRole.ADMIN)(self.user), self.user)


if __name__ == "__main__":
    unittest.main()
