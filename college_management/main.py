from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

import models
from database import engine
from routers import departments, students, auth, chatbot
from exceptions import (
    CollegeManagementException,
    DepartmentNotFoundException,
    StudentNotFoundException,
    DepartmentNameAlreadyExistsException,
)
import schemas

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="College Management System",
    version="1.0.0",
    description="A complete college management system for managing departments and students",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
)

# Include routers
app.include_router(departments.router)
app.include_router(students.router)
app.include_router(auth.router)
app.include_router(chatbot.router)


# Exception handlers
@app.exception_handler(DepartmentNotFoundException)
async def department_not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "detail": str(exc),
            "error_code": "DEPARTMENT_NOT_FOUND",
            "status_code": 404,
        }
    )


@app.exception_handler(StudentNotFoundException)
async def student_not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "detail": str(exc),
            "error_code": "STUDENT_NOT_FOUND",
            "status_code": 404,
        }
    )


@app.exception_handler(DepartmentNameAlreadyExistsException)
async def department_exists_handler(request, exc):
    return JSONResponse(
        status_code=409,
        content={
            "detail": str(exc),
            "error_code": "DEPARTMENT_ALREADY_EXISTS",
            "status_code": 409,
        }
    )


@app.exception_handler(CollegeManagementException)
async def college_exception_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={
            "detail": str(exc),
            "error_code": "APPLICATION_ERROR",
            "status_code": 400,
        }
    )


@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": f"Validation error: {str(exc)}",
            "error_code": "VALIDATION_ERROR",
            "status_code": 422,
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred. Please try again later.",
            "error_code": "INTERNAL_SERVER_ERROR",
            "status_code": 500,
        }
    )


# Static files for HTML
try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
except RuntimeError:
    pass


@app.get("/")
def read_root():
    return FileResponse("static/index.html")


@app.get("/index.html")
def get_index():
    return FileResponse("static/index.html")


@app.get("/login")
def get_login():
    return FileResponse("static/login.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
