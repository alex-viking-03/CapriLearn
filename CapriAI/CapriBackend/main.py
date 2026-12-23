from fastapi import FastAPI
from Security.TokenService import validate_configuration

from Controllers import (AdminController,
                         AuthController,
                         CapriController,
                         CourseController,
                         CourseAuthoringController,
                         LectureController,
                         TaskController,
                         UserController,
                         LessonController,
                         CodeExecutionController,
                         LessonProgressController,
                         GameLevelController)

validate_configuration()

app = FastAPI(
    title = "Capri API",
    description = "Backend and AI engine for Capri",
    version = "0.1.0"
)

app.include_router(CapriController.router)
app.include_router(TaskController.router)
app.include_router(UserController.router)
app.include_router(CourseController.router)
app.include_router(CourseAuthoringController.router)
app.include_router(AuthController.router)
app.include_router(AdminController.router)
app.include_router(LectureController.router)
app.include_router(LessonController.router)
app.include_router(CodeExecutionController.router)
app.include_router(LessonProgressController.router)
app.include_router(GameLevelController.router)
