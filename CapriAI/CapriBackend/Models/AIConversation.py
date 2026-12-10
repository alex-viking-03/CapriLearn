from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship



from Database import Base

from datetime import datetime, timezone

if TYPE_CHECKING:
    from Models.AIMessage import AIMessage

class AIConversation(Base):
    __tablename__ = "ai_conversations"

    __table_args__ = (UniqueConstraint("user_id", "task_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete = "CASCADE"), nullable = False)
    task_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("lesson_tasks.id", ondelete = "CASCADE"), nullable = True, default = None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable = False, default = lambda: datetime.now(timezone.utc))

    messages: Mapped[list["AIMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True
        )