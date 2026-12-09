from sqlalchemy.orm import Session
from sqlalchemy import select

from Exceptions.TaskNotFoundException import TaskNotFoundException

from DTOs.CapriDTOs.CapriMessageDTO import CapriMessageRequestDTO
from DTOs.CapriDTOs.CapriTaskContextDTO import CapriTaskContextDTO
from DTOs.CodeDTOs.CodeExecutionResult import CodeExecutionResult
from DTOs.CodeDTOs.CodeReviewResultDTO import CodeReviewResultDTO

from Models.AIConversation import AIConversation
from Models.AIMessage import AIMessage
from Models.User import User
from Models.LessonTask import LessonTask
from Models.Lesson import Lesson
from Models.Course import Course

from Services.CapriAIService import send_message_to_capri

from Enums.AIRoles import AIRoles

def get_or_create_conversation(user_id: int, task_id: int, db: Session):
    user = db.get(User, user_id)
    if user is None:
        return "User not found"

    task = db.get(LessonTask, task_id)
    if task is None:
        return "Task not found"
    
    statement = (select(AIConversation)
                 .where(AIConversation.user_id == user.id,
                        AIConversation.task_id == task.id)
                 )

    conversation = db.scalar(statement)

    if conversation is not None:
        return conversation

    new_conversation = AIConversation(
        user_id = user.id,
        task_id = task.id)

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
        return None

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

def process_capri_message(request: CapriMessageRequestDTO,
                          db: Session,
                          checkup_results: CodeExecutionResult | None,
                          code_review: CodeReviewResultDTO | None):
    task_context = get_task_context(request.task_id, db)
    conversation = get_or_create_conversation(request.user_id, request.task_id, db)

    if conversation == "Task not found":
        return conversation
    if conversation == "User not found":
        return conversation

    message = add_message(conversation.id, AIRoles.USER, request.content, db)

    if message is None:
        return "Conversation not found"

    context = get_conversation_history(conversation.id, db)

    capri_response = send_message_to_capri(context, task_context, checkup_results, code_review)

    assistant_message = add_message(conversation.id, AIRoles.ASSISTANT, capri_response, db)

    if assistant_message is None:
        return "Conversation not found"

    return capri_response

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