# Employee Management API

A layered FastAPI CRUD service backed by MySQL. Supply the employee ID (`eid`) manually when creating a record.

## Setup

1. Copy `.env.example` to `.env` and set your MySQL connection values. `.env` is ignored by Git.
2. Create and activate a virtual environment, then install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Create the database and `employees` table:

   ```bash
   python -m app.db.init_db
   ```

4. Start the API:

   ```bash
   uvicorn app.main:app --reload
   ```

5. Open Swagger UI at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

The API also initializes the database and table on startup, so the explicit setup command is optional after configuring MySQL.

## Layers

- `app/routes`: HTTP endpoints and dependency wiring.
- `app/services`: employee use cases and not-found handling.
- `app/repositories`: SQLAlchemy persistence operations.
- `app/models` and `app/db`: ORM model, engine, sessions, and schema setup.
- `app/schemas`: Pydantic request/response validation.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/employees` | Add an employee with a manually supplied `eid` |
| `GET` | `/employees` | Get all employees |
| `GET` | `/employees/{eid}` | Get one employee |
| `PUT` | `/employees/{eid}` | Replace an employee's editable fields |
| `DELETE` | `/employees/{eid}` | Delete one employee |
| `DELETE` | `/employees` | Delete all employees; returns the deleted count |
| `GET` | `/health` | Health check |

Validation rules: `eid` must be positive; names and designation are 2-100 non-blank characters; age is 18-100; salary must be non-negative with at most two decimal places. Invalid input returns `422`, duplicate IDs return `409`, and missing employee IDs return `404`.

## Tests

Run `pytest`. Tests use an in-memory SQLite database and do not modify the MySQL database.

## React frontend

Start the FastAPI server on port `8000`, then in a second terminal run:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally [http://localhost:5173](http://localhost:5173)). The Vite dev server proxies `/employees` and `/health` to FastAPI. The frontend uses Axios and validates employee IDs, names, age, salary, and designation before sending requests.