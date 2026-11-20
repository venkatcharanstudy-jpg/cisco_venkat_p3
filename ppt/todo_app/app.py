"""Business-oriented To-Do List web application built with Flask.

Tasks are stored in an in-memory list, so they are lost when the server stops.
Each task is a dictionary with the keys ``task``, ``priority``, ``category``
and ``due_date``.
"""

from datetime import date

from flask import Flask, abort, redirect, render_template, request, url_for

app = Flask(__name__)

PRIORITIES = ("High", "Medium", "Low")
CATEGORIES = ("Work", "Personal", "Health")

tasks = []


def count_tasks_by_priority(tasks, priority):
    """Count the tasks that have the given priority.

    Args:
        tasks (list[dict]): Tasks to inspect, each with a ``priority`` key.
        priority (str): Priority to count, such as ``"High"``.

    Returns:
        int: Number of tasks whose priority equals ``priority``.
    """
    count = 0
    for task in tasks:
        if task['priority'] == priority:
            count += 1
    return count


@app.route('/')
def index():
    """Render the to-do list page.

    Tasks are shown sorted by due date. Each row keeps its position in the
    underlying list so that the Delete button removes the correct task.

    Returns:
        str: The rendered ``index.html`` template.
    """
    indexed_tasks = sorted(enumerate(tasks), key=lambda item: item[1]['due_date'])
    return render_template(
        'index.html',
        indexed_tasks=indexed_tasks,
        priorities=PRIORITIES,
        categories=CATEGORIES,
        today=date.today().isoformat(),
    )


@app.route('/add', methods=['POST'])
def add_task():
    """Add a new task from the submitted form and redirect to the list.

    All fields are required. Invalid input is rejected with HTTP 400.

    Returns:
        werkzeug.wrappers.Response: A redirect to the index page.
    """
    name = request.form.get('task', '').strip()
    priority = request.form.get('priority', '')
    category = request.form.get('category', '')
    due_date = request.form.get('due_date', '')

    if not name or priority not in PRIORITIES or category not in CATEGORIES:
        abort(400)
    try:
        date.fromisoformat(due_date)
    except ValueError:
        abort(400)

    tasks.append({
        'task': name,
        'priority': priority,
        'category': category,
        'due_date': due_date,
    })
    return redirect(url_for('index'))


@app.route('/delete/<int:index>', methods=['POST'])
def delete_task(index):
    """Delete the task at the given position in the list.

    Args:
        index (int): Position of the task in the in-memory list.

    Returns:
        werkzeug.wrappers.Response: A redirect to the index page.
    """
    if 0 <= index < len(tasks):
        tasks.pop(index)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)
