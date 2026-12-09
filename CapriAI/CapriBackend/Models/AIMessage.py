from Enums import AIRoles
from sqlalchemy import Enum as SQLAlchemyEnum

from Database import Base

from sqlalchemy import DateTime, Integer, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Models.AIConversation import AIConversation

from datetime import datetime, timezone
class AIMessage(Base):
    __tablename__ = "ai_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[AIRoles.AIRoles] = mapped_column(
        SQLAlchemyEnum(
            AIRoles.AIRoles,
            values_callable = lambda enum: [item.value for item in enum]
            ),
        nullable=False
        )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), nullable = False, default = lambda: datetime.now(timezone.utc))

    conversation: Mapped["AIConversation"] = relationship(back_populates = "messages")