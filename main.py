import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Query, Path as FastAPIPath, Depends, HTTPException, Security
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.exceptions import RequestValidationError
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, Field, field_validator
from mysql.connector import Error as MySQLError

# Load .env from fastapi-gemini-chatbot/.env before reading EMP_API_KEY
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / "fastapi-gemini-chatbot" / ".env", override=True)

from database import get_connection, init_db
from chat_router import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Employee Management API",
    version="2.0.0",
    lifespan=lifespan,
)

WIDGET_INJECT_CODE = """
<style>
  #gemini-fab {
    position: fixed; bottom: 24px; right: 24px; width: 60px; height: 60px;
    border-radius: 50%; background: #1a73e8; color: #fff; border: none;
    box-shadow: 0 4px 14px rgba(0,0,0,0.25); cursor: pointer; z-index: 99999;
    display: flex; align-items: center; justify-content: center;
  }
  #gemini-fab:hover { background: #1557b0; }
  #gemini-popup {
    position: fixed; bottom: 96px; right: 24px; width: 380px; height: 520px;
    max-width: calc(100vw - 32px); max-height: calc(100vh - 120px);
    border: none; border-radius: 12px; box-shadow: 0 8px 30px rgba(0,0,0,0.2);
    display: none; z-index: 99999; background: #fff;
  }
</style>
<button id="gemini-fab" title="AI Assistant" onclick="
  const f = document.getElementById('gemini-popup');
  f.style.display = f.style.display === 'block' ? 'none' : 'block';
">
  <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor">
    <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/>
  </svg>
</button>
<iframe id="gemini-popup" src="/chatbot-ui"></iframe>
</body>
"""


@app.middleware("http")
async def inject_chatbot_widget(request: Request, call_next):
    response = await call_next(request)
    if (
        request.url.path != "/chatbot-ui"
        and "text/html" in response.headers.get("content-type", "")
    ):
        body = b"".join([chunk async for chunk in response.body_iterator])
        html = body.decode("utf-8").replace("</body>", WIDGET_INJECT_CODE)
        headers = dict(response.headers)
        headers.pop("content-length", None)
        return Response(
            content=html,
            status_code=response.status_code,
            headers=headers,
            media_type="text/html",
        )
    return response


# ========================================
# STEP 0: BASIC SECURITY CONFIGURATION
# ========================================

API_KEY = os.getenv("EMP_API_KEY", "super-secret-admin-key-2026")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(request: Request, api_key: str = Security(api_key_header)):
    """Allows same-origin requests from the Employee Web UI without an API key,
    while requiring a valid X-API-Key header for external API callers."""
    referer = request.headers.get("referer", "")
    origin = request.headers.get("origin", "")
    host = request.headers.get("host", "")

    # Bypass API key check if request originates from the built-in Web UI (excluding Swagger /docs)
    is_from_ui = (
        host
        and (origin.endswith(host) or referer.startswith((f"http://{host}/", f"https://{host}/")))
        and "/docs" not in referer
        and "/redoc" not in referer
    )
    if is_from_ui:
        return "ui-session"

    if not api_key or not secrets.compare_digest(api_key, API_KEY):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API Key. Provide a valid 'X-API-Key' header.",
        )
    return api_key


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:8000", "http://127.0.0.1:9999"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path == "/chatbot-ui":
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
    else:
        response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Cache-Control"] = "no-store"
    return response


# ========================================
# STEP 1: GLOBAL EXCEPTION HANDLING
# ========================================

class EmployeeException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


@app.exception_handler(EmployeeException)
async def global_exception_handler(request: Request, exc: EmployeeException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "message": exc.message},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "message": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "message": "Validation Failed",
            "errors": [
                {
                    "field": ".".join(str(x) for x in error["loc"]),
                    "message": error["msg"],
                }
                for error in exc.errors()
            ],
        },
    )


@app.exception_handler(MySQLError)
async def mysql_exception_handler(request: Request, exc: MySQLError):
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": f"Database error: {exc.msg}"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": "An unexpected internal server error occurred."},
    )


# ========================================
# STEP 2: EMPLOYEE MODEL WITH STRICT VALIDATION
# ========================================

class Employee(BaseModel):
    id: int = Field(..., gt=0, le=999999, description="ID must be between 1 and 999999")
    name: str = Field(..., min_length=3, max_length=30, pattern=r"^[A-Za-z\s\.\-]+$")
    age: int = Field(..., ge=18, le=60, description="Age must be between 18 and 60")
    salary: float = Field(..., ge=25000, le=10000000, allow_inf_nan=False)
    desig: str = Field(..., min_length=3, max_length=30, pattern=r"^[A-Za-z\s\-]+$")

    @field_validator("name", "desig", mode="before")
    @classmethod
    def sanitize_strings(cls, value: str) -> str:
        if isinstance(value, str):
            cleaned = " ".join(value.strip().split())
            if len(cleaned) < 3:
                raise ValueError("Must contain at least 3 non-whitespace characters")
            return cleaned
        return value


# ========================================
# STEP 3: EMPLOYEE REST APIs (MYSQL)
# ========================================

@app.get("/", include_in_schema=False)
def home():
    html_path = Path(__file__).parent / "static" / "index.html"
    if not html_path.is_file():
        raise EmployeeException("Frontend UI file not found", 404)
    return FileResponse(html_path)


@app.post("/addEmployee", status_code=201, dependencies=[Depends(verify_api_key)])
def add_employee(employee: Employee):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM employees WHERE id = %s", (employee.id,))
        if cursor.fetchone():
            raise EmployeeException("Employee ID Already Exists", 400)

        cursor.execute(
            "INSERT INTO employees (id, name, age, salary, desig) VALUES (%s, %s, %s, %s, %s)",
            (employee.id, employee.name, employee.age, employee.salary, employee.desig),
        )
        conn.commit()
        return {"status": "success", "message": "Employee Added Successfully", "data": employee}
    finally:
        cursor.close()
        conn.close()


@app.get("/getAllEmployees", response_model=List[Employee])
def get_all_employees():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, age, salary, desig FROM employees")
        rows = cursor.fetchall()
        if not rows:
            raise EmployeeException("No Employees Available", 404)
        return rows
    finally:
        cursor.close()
        conn.close()


@app.get("/employeeByID/{id}", response_model=Employee)
def get_employee_by_id(
    id: int = FastAPIPath(..., gt=0, le=999999, description="Valid Employee ID")
):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, age, salary, desig FROM employees WHERE id = %s", (id,))
        row = cursor.fetchone()
        if not row:
            raise EmployeeException("Employee Not Found", 404)
        return row
    finally:
        cursor.close()
        conn.close()


@app.get("/employeeByName/{name}", response_model=Employee)
def get_employee_by_name(
    name: str = FastAPIPath(..., min_length=3, max_length=30, pattern=r"^[A-Za-z\s\.\-]+$")
):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, age, salary, desig FROM employees WHERE LOWER(name) = %s",
            (name.strip().lower(),),
        )
        row = cursor.fetchone()
        if not row:
            raise EmployeeException("Employee Name Not Found", 404)
        return row
    finally:
        cursor.close()
        conn.close()


@app.get("/employeeByDesignation/{desig}", response_model=List[Employee])
def get_employee_by_designation(
    desig: str = FastAPIPath(..., min_length=3, max_length=30, pattern=r"^[A-Za-z\s\-]+$")
):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, age, salary, desig FROM employees WHERE LOWER(desig) = %s",
            (desig.strip().lower(),),
        )
        rows = cursor.fetchall()
        if not rows:
            raise EmployeeException("Designation Not Found", 404)
        return rows
    finally:
        cursor.close()
        conn.close()


@app.put("/updateEmployee/{id}", dependencies=[Depends(verify_api_key)])
def update_employee(
    employee: Employee,
    id: int = FastAPIPath(..., gt=0, le=999999),
):
    if employee.id != id:
        raise EmployeeException("Employee ID in body must match URL ID", 400)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE employees SET name = %s, age = %s, salary = %s, desig = %s WHERE id = %s",
            (employee.name, employee.age, employee.salary, employee.desig, id),
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise EmployeeException("Employee Not Found", 404)
        return {"status": "success", "message": "Employee Updated Successfully", "data": employee}
    finally:
        cursor.close()
        conn.close()


@app.patch("/updateSalary/{id}", dependencies=[Depends(verify_api_key)])
def update_salary(
    id: int = FastAPIPath(..., gt=0, le=999999),
    salary: float = Query(..., ge=25000, le=10000000, allow_inf_nan=False),
):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("UPDATE employees SET salary = %s WHERE id = %s", (salary, id))
        conn.commit()
        if cursor.rowcount == 0:
            raise EmployeeException("Employee Not Found", 404)

        cursor.execute("SELECT id, name, age, salary, desig FROM employees WHERE id = %s", (id,))
        updated_emp = cursor.fetchone()
        return {"status": "success", "message": "Employee Salary Updated Successfully", "data": updated_emp}
    finally:
        cursor.close()
        conn.close()


@app.delete("/deleteEmployee/{id}", dependencies=[Depends(verify_api_key)])
def delete_employee(
    id: int = FastAPIPath(..., gt=0, le=999999),
):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM employees WHERE id = %s", (id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise EmployeeException("Employee Not Found", 404)
        return {"status": "success", "message": "Employee Deleted Successfully"}
    finally:
        cursor.close()
        conn.close()


@app.delete("/deleteAllEmployees", dependencies=[Depends(verify_api_key)])
def delete_all_employees():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM employees")
        conn.commit()
        if cursor.rowcount == 0:
            raise EmployeeException("No Employees Available", 404)
        return {"status": "success", "message": "All Employees Deleted Successfully"}
    finally:
        cursor.close()
        conn.close()


app.include_router(chat_router)
=======
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

@app.get('/')
def home():
    return {'Message': ' Welcome to the HOME PAGE'}

class employee(BaseModel):
    id: int
    name: str
    age: int
    salary: float
    desig: str

emps = []

@app.post('/add')
def add(emp: employee):
    emps.append(emp)
    return {'Message': 'Employee added successfully.........!!!!!'}

@app.get('/allemps')
def allemps():
    return emps
>>>>>>> d399d3fcd118be190a04d25b71a314c044fc2b7a
