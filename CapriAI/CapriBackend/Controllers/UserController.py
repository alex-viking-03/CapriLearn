from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from CapriBackend.Database import get_db
from CapriBackend.Models import Course

router = APIRouter(
    tags=["Users"],
    prefix="api/users")

@router.get("/{user_id}/courses")
def users_courses(user_id: int,
                  db: Session = Depends(get_db)):
    pass