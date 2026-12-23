import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

_database_target = os.getenv("CAPRI_DATABASE_TARGET")
if _database_target is None:
    # Keep the existing local application configuration unless test mode is explicit.
    DATABASE_URL = "mysql+pymysql://root:hram2008@localhost:3306/capri"
elif _database_target == "capri_test":
    _config_file = os.getenv("CAPRI_DATABASE_CONFIG_FILE")
    if _config_file:
        load_dotenv(_config_file, override=False)

    _test_database_url = os.getenv("CAPRI_DATABASE_URL")
    if not _test_database_url:
        raise RuntimeError("CAPRI_DATABASE_URL is required for explicit capri_test mode")

    try:
        _test_url = make_url(_test_database_url)
    except Exception:
        raise RuntimeError("CAPRI_DATABASE_URL is invalid") from None

    if (
        _test_url.drivername != "mysql+pymysql"
        or _test_url.database != "capri_test"
        or (_test_url.username or "").lower() == "root"
        or not _test_url.username
        or not _test_url.password
        or _test_url.host not in ("127.0.0.1", "localhost", "::1")
    ):
        raise RuntimeError(
            "capri_test mode requires a non-root local MySQL account and a URL targeting capri_test"
        )
    DATABASE_URL = _test_database_url
else:
    raise RuntimeError("CAPRI_DATABASE_TARGET must be unset or explicitly set to capri_test")

engine = create_engine(
    DATABASE_URL,
    echo = False
    )

SessionLocal = sessionmaker(
    bind = engine,
    autoflush = False,
    autocommit = False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
