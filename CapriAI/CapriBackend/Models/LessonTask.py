from sqlalchemy import String, Integer, Text, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from Database import Base

class LessonTask(Base):
    __tablename__ = "lesson_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    starter_code: Mapped[str] = mapped_column(Text, nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)

    game_level_is_required: Mapped[bool] = mapped_column(
    Boolean,
    nullable=False,
    default=False,
    server_default="0")

    game_level: Mapped["GameLevel | None"] = relationship(
        back_populates="task",
        uselist=False,
        cascade="all, delete-orphan"
        )