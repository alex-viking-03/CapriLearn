from sqlalchemy import JSON, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from Database import Base

class GameLevel(Base):
    __tablename__ = "game_levels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("lesson_tasks.id", ondelete="CASCADE"), nullable=False, unique=True)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    entities: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    mechanics: Mapped[dict] = mapped_column(JSON, nullable=False)

    task: Mapped["LessonTask"] = relationship(back_populates="game_level")  