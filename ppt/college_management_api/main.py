from fastapi import FastAPI

from database import Base, engine
from routers import departments, students

Base.metadata.create_all(bind=engine)

app = FastAPI(title="College Management System API")

app.include_router(departments.router)
app.include_router(students.router)


@app.get("/")
def root():
    """Return a status message confirming the API is running."""
    return {"message": "College Management System API is running"}
