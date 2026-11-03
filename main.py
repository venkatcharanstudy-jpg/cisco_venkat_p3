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