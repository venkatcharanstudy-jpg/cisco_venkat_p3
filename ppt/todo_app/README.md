# To-Do List Application

A business-oriented to-do list web app built with Python and Flask. Add tasks
with a priority (High, Medium, Low), a category (Work, Personal, Health) and a
due date, view them in a table sorted by due date, and delete them when they
are finished.

Tasks are stored in an in-memory Python list, so they are cleared when the
server stops. No database is used.

## Project structure

```
todo_app/
├── app.py                 # Flask routes, task storage and helper functions
├── templates/
│   └── index.html         # Single-page UI with inline CSS
├── test_app.py            # pytest unit tests
└── README.md
```

## Setup

Run these commands from the `todo_app` folder.

1. Create the virtual environment:

   ```powershell
   python -m venv .venv
   ```

2. Activate it:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

   On macOS or Linux, use `source .venv/bin/activate`.

3. Install the dependencies:

   ```powershell
   pip install flask pytest
   ```

## Running the app

```powershell
python app.py
```

Open http://127.0.0.1:5000 in your browser. Press `Ctrl+C` in the terminal to
stop the server.

## Running the tests

```powershell
python -m pytest test_app.py -v
```

## Notes

- All fields are required when adding a task. The server rejects incomplete
  or invalid submissions with HTTP 400.
- Because tasks live only in memory, restarting the server removes all tasks.
