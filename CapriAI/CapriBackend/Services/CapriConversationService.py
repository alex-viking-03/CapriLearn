from sqlalchemy.orm import Session
from sqlalchemy import select

from Exceptions.TaskNotFoundException import TaskNotFoundException
from Exceptions.UserNotFoundException import UserNotFoundException
from Exceptions.ConversationNotFoundException import ConversationNotFoundException

from DTOs.CapriDTOs.CapriSubmissionDTO import CapriSubmissionDTO
from DTOs.CapriDTOs.CapriMessageDTO import CapriMessageRequestDTO, CapriMessageResponseDTO
from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeSubmissionRequestDTO import CodeSubmissionRequestDTO
from DTOs.GameDTOs.GameResultDTO import GameResultDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeExecutionContext import CodeExecutionContext
from DTOs.CodeDTOs.CodeSubmissionResponseDTO import CodeSubmissionResponseDTO

from Services.CodeExecutionService import execute_code
from Services.CodeReviewAIService import review_student_code

from Models.AIConversation import AIConversation
from Models.AIMessage import AIMessage
from Models.User import User
from Models.LessonTask import LessonTask
from Models.Lesson import Lesson
from Models.Course import Course

from Services.CapriAIService import send_message_to_capri
from Services.GameLevelService import get_game_level_by_task_id

from Enums.AIRoles import AIRoles

import logging
from Services.CodeReviewAIService import create_uncertain_result

logger = logging.getLogger(__name__)

def get_or_create_conversation(user_id: int, db: Session, task_id: int | None = None):
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFoundException("User not found")
    
    statement = (select(AIConversation)
                 .where(AIConversation.user_id == user.id,
                        AIConversation.task_id == task_id)
                 )

    conversation = db.scalar(statement)

    if conversation is not None:
        return conversation

    new_conversation = AIConversation(
        user_id = user.id,
        task_id = task_id)

    try:
        db.add(new_conversation)
        db.commit()
        db.refresh(new_conversation)
    except:
        db.rollback()
        raise

    return new_conversation

def add_message(conversation_id: int, role: AIRoles, content: str, db: Session):
    conversation = db.get(AIConversation, conversation_id)

    if conversation is None:
        raise ConversationNotFoundException("Conversation not found")

    message = AIMessage(
        conversation_id = conversation.id,
        role = role,
        content = content)

    try:
        db.add(message)
        db.commit()
        db.refresh(message)
    except:
        db.rollback()
        raise

    return message

def get_conversation_history(conversation_id: int, db: Session):
    statement = (select(AIMessage)
                 .where(AIMessage.conversation_id == conversation_id)
                 .order_by(AIMessage.created_at.desc(), AIMessage.id.desc())
                 .limit(30)
                 )

    messages = db.scalars(statement).all()

    messages = messages[::-1]

    response = ""
    
    for message in messages:
        response += f"{message.role.value}: {message.content}\n"

    return response

def build_checkup_result(game: GameResultDTO, require_completion: bool) -> CodeExecutionResult:
    if require_completion:
        completed = game.status == "Completed"
        message = "Игровой уровень пройден" if completed else "Игровой уровень не пройден"
    else:
        completed = True
        message = "В этом задании проходить игровой уровень не нужно"

    return CodeExecutionResult(
        response=CodeSubmissionResponseDTO(
            is_correct=completed, passed_tests=0, total_tests=0, message=message),
        context=CodeExecutionContext(
            is_correct=completed, passed_tests=0, total_tests=0,
            stdout=game.output, stderr="", error_message=None, timed_out=False))

def process_capri_message(request: CapriMessageRequestDTO | CapriSubmissionDTO,
                          db: Session):
    if isinstance(request, CapriSubmissionDTO):
        task_context = get_task_context(task_id=request.task_id, db=db)
        conversation = get_or_create_conversation(user_id=request.user_id, db=db, task_id=request.task_id)
        
        level = get_game_level_by_task_id(db, request.task_id)
        require_completion = level.mechanics.get("RequireCompletion", True)
        checkup_results = build_checkup_result(request.game_result, require_completion)

        try:
            code_review = review_student_code(code=request.content, task_context=task_context, checkup_result=checkup_results)
        except Exception:
            logger.exception("Code review failed")
            code_review = create_uncertain_result("Сервис проверки сейчас недоступен")

    elif isinstance(request, CapriMessageRequestDTO):
        conversation = get_or_create_conversation(user_id=request.user_id, db=db)
    else:
        raise TypeError("Unsupported Capri request type")

    add_message(conversation_id=conversation.id, role=AIRoles.USER, content=request.content, db=db)

    context = get_conversation_history(conversation_id=conversation.id, db=db)

    if isinstance(request, CapriSubmissionDTO):
        try:
            capri_response = send_message_to_capri(user_message=context, task_context=task_context, checkup_results=checkup_results, code_review=code_review)
        except Exception:
            logger.exception("Capri response failed")
            capri_response = "Я сейчас не могу ответить. Попробуй запустить решение ещё раз чуть позже."

    elif isinstance(request, CapriMessageRequestDTO):
        capri_response = send_message_to_capri(user_message=context)
    else:
        raise TypeError("Unsupported Capri request type")

    add_message(conversation_id=conversation.id, role=AIRoles.ASSISTANT, content=capri_response, db=db)

    if isinstance(request, CapriSubmissionDTO):
        return CapriMessageResponseDTO(response=capri_response, verdict=code_review.verdict)
    elif isinstance(request, CapriMessageRequestDTO):
        return CapriMessageResponseDTO(response=capri_response)
    else:
        raise TypeError("Unsupported Capri request type")

def get_task_context(task_id: int, db: Session):
    statement = (select(LessonTask, Course)
                 .join(Lesson, LessonTask.lesson_id == Lesson.id)
                 .join(Course, Lesson.course_id == Course.id)
                 .where(LessonTask.id == task_id))

    task_data = db.execute(statement).first()

    if task_data is None:
        raise TaskNotFoundException("Task not found")
    
    task, course = task_data

    return CapriTaskContextDTO(
        task_id=task.id,
        task_title=task.title,
        task_description=task.description,
        task_instructions=task.instructions,
        language=course.language)