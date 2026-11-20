"""Unit tests for count_tasks_by_priority() in app.py."""

from app import count_tasks_by_priority


def make_task(priority):
    """Build a minimal task dictionary with the given priority."""
    return {'task': 'Sample', 'priority': priority, 'category': 'Work', 'due_date': '2030-01-01'}


def test_empty_task_list_returns_zero():
    assert count_tasks_by_priority([], 'High') == 0


def test_one_matching_task_returns_one():
    tasks = [make_task('High')]
    assert count_tasks_by_priority(tasks, 'High') == 1


def test_several_matching_tasks_are_all_counted():
    tasks = [make_task('High'), make_task('High'), make_task('High'), make_task('Low')]
    assert count_tasks_by_priority(tasks, 'High') == 3


def test_no_matching_tasks_returns_zero():
    tasks = [make_task('Low'), make_task('Medium')]
    assert count_tasks_by_priority(tasks, 'High') == 0
