import os
from datetime import datetime, timedelta, timezone

import jwt
from jwt import InvalidTokenError


ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
SECRET_ENV_VAR = "CAPRI_JWT_SECRET"


def _get_secret() -> str:
    secret = os.getenv(SECRET_ENV_VAR)
    if not secret or not secret.strip():
        raise RuntimeError(
            f"{SECRET_ENV_VAR} must be configured before issuing or validating JWTs"
        )
    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError(f"{SECRET_ENV_VAR} must contain at least 32 bytes")
    return secret


def validate_configuration() -> None:
    """Fail application startup when the JWT signing secret is invalid."""
    _get_secret()


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, _get_secret(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> int:
    """Validate an access token and return its user ID claim."""
    payload = jwt.decode(
        token,
        _get_secret(),
        algorithms=[ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )

    subject = payload.get("sub")
    try:
        user_id = int(subject)
    except (TypeError, ValueError) as ex:
        raise InvalidTokenError("Token subject must be a user ID") from ex

    if user_id <= 0:
        raise InvalidTokenError("Token subject must be a positive user ID")

    return user_id
