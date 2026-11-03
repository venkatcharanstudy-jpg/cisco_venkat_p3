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

@app.get('/get_id/{id}')

def get_id(id:int):
    for i in emps:
        if i.id ==id:
            return i
    return {'Message':'Not found'}

@app.delete('/delete_id/{id}')

def delete_id(id:int):
    for i in emps:
        if i.id ==id:
            emps.remove(i)
            return {'Message':'Removed Sucessfully....!!!!'}
    return {'Message':'Not Found'}

@app.delete('/delete_all')

def delete_all():
    emps.clear()
    return {'Message':'All Removed Sucessfully....!!!!'}

@app.put('/update/{id}')

def update(id:int,u:employee):
    for i in emps:
        if i.id==id:
            i.name=u.name
            i.age=u.age
            i.salary=u.salary
            i.desig=u.desig
            return {'Message':'Employee Updated sucessfully'}

@app.get("/empCount")
def empCount():
    return {"totalEmployees": len(emps)}

@app.get("/empdesig/{desig}")
def empdesig(desig: str):
    result = []
    for emp in emps:
        if emp.desig.lower() == desig.lower():
            result.append(emp)
    return result

@app.get("/empsalary/{salary}")
def empsalary(salary: float):
    result = []
    for emp in emps:
        if emp.salary > salary:
            result.append(emp)
    return result

