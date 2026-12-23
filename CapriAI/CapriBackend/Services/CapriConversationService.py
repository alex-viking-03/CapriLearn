import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from DTOs.CapriDTOs.CapriMessageDTO import CapriMessageRequestDTO, CapriMessageResponseDTO
from DTOs.CapriDTOs.CapriSubmissionDTO import CapriSubmissionDTO
from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from Enums.AIRoles import AIRoles
from Exceptions.ConversationNotFoundException import ConversationNotFoundException
from Exceptions.TaskNotFoundException import TaskNotFoundException
from Exceptions.UserNotFoundException import UserNotFoundException
from Models.AIConversation import AIConversation
from Models.AIMessage import AIMessage
from Models.Course import Course
from Models.Lesson import Lesson
from Models.LessonTask import LessonTask
from Models.User import User
from Services.CapriAIService import send_message_to_capri
from Services.CodeReviewAIService import create_uncertain_result, review_student_code
from Services.AuthorizationService import get_course_for_task, require_course_view
from Services.GameLevelService import get_game_level_by_task_id

logger = logging.getLogger(__name__)


def get_or_create_conversation(user_id: int, db: Session, task_id: int | None = None):
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFoundException("User not found")

    statement = select(AIConversation).where(
        AIConversation.user_id == user.id,
        AIConversation.task_id == task_id,
    )
    conversation = db.scalar(statement)
    if conversation is not None:
        return conversation

    conversation = AIConversation(user_id=user.id, task_id=task_id)
    try:
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    except Exception:
        db.rollback()
        raise
    return conversation


def add_message(conversation_id: int, role: AIRoles, content: str, db: Session):
    conversation = db.get(AIConversation, conversation_id)
    if conversation is None:
        raise ConversationNotFoundException("Conversation not found")

    message = AIMessage(conversation_id=conversation.id, role=role, content=content)
    try:
        db.add(message)
        db.commit()
        db.refresh(message)
    except Exception:
        db.rollback()
        raise
    return message


def get_conversation_history(conversation_id: int, db: Session):
    statement = (
        select(AIMessage)
        .where(AIMessage.conversation_id == conversation_id)
        .order_by(AIMessage.created_at.desc(), AIMessage.id.desc())
        .limit(30)
    )
    messages = list(db.scalars(statement).all())[::-1]
    return "".join(f"{message.role.value}: {message.content}\n" for message in messages)


def process_capri_message(
    request: CapriMessageRequestDTO | CapriSubmissionDTO,
    db: Session,
    current_user: User,
):
    task_context = None
    game_result = None
    game_completion_required = True
    code_review = None

    if isinstance(request, CapriSubmissionDTO):
        require_course_view(current_user, get_course_for_task(db, request.task_id))
        task_context = get_task_context(task_id=request.task_id, db=db)
        game_result = request.game_result
        level = get_game_level_by_task_id(db, request.task_id)
        game_completion_required = (
            (level.mechanics or {}).get("RequireCompletion", True)
            if level is not None
            else False
        )
        conversation = get_or_create_conversation(
            user_id=current_user.id, db=db, task_id=request.task_id
        )
        try:
            code_review = review_student_code(
                code=request.content,
                task_context=task_context,
                execution_result=CodeExecutionResult(
                    stdout=game_result.output,
                    exit_code=None,
                ),
                game_result=game_result,
                game_completion_required=game_completion_required,
            )
        except Exception:
            logger.exception("Code review failed")
            code_review = create_uncertain_result("Сервис проверки сейчас недоступен")
    elif isinstance(request, CapriMessageRequestDTO):
        conversation = get_or_create_conversation(user_id=current_user.id, db=db)
    else:
        raise TypeError("Unsupported Capri request type")

    add_message(conversation_id=conversation.id, role=AIRoles.USER, content=request.content, db=db)
    context = get_conversation_history(conversation_id=conversation.id, db=db)

    if isinstance(request, CapriSubmissionDTO):
        try:
            capri_response = send_message_to_capri(
                user_message=context,
                task_context=task_context,
                game_result=game_result,
                game_completion_required=game_completion_required,
                code_review=code_review,
            )
        except Exception:
            logger.exception("Capri response failed")
            capri_response = "Я сейчас не могу ответить. Попробуй запустить решение ещё раз чуть позже."
    else:
        try:
            capri_response = send_message_to_capri(user_message=context)
        except Exception:
            logger.exception("Capri message response failed")
            capri_response = "Я сейчас не могу ответить. Попробуй написать ещё раз чуть позже."

    add_message(
        conversation_id=conversation.id,
        role=AIRoles.ASSISTANT,
        content=capri_response,
        db=db,
    )

    if isinstance(request, CapriSubmissionDTO):
        return CapriMessageResponseDTO(response=capri_response, verdict=code_review.verdict)
    return CapriMessageResponseDTO(response=capri_response)


def get_task_context(task_id: int, db: Session):
    statement = (
        select(LessonTask, Course)
        .join(Lesson, LessonTask.lesson_id == Lesson.id)
        .join(Course, Lesson.course_id == Course.id)
        .where(LessonTask.id == task_id)
    )
    task_data = db.execute(statement).first()
    if task_data is None:
        raise TaskNotFoundException("Task not found")

    task, course = task_data
    return CapriTaskContextDTO(
        task_id=task.id,
        task_title=task.title,
        task_description=task.description,
        task_instructions=task.instructions,
        language=course.language,
    )
