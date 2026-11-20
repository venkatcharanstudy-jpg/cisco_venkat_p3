from flask import Flask, jsonify

from connection import getSqliteConnection

app = Flask(__name__)


@app.route('/studentDepartments', methods=['GET'])
def get_student_departments():
    """Return every student's name together with their department name."""
    conn = getSqliteConnection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT students.StudentName, departments.DepartmentName
        FROM students
        JOIN departments ON students.DepartmentId = departments.DepartmentId
    ''')
    rows = cursor.fetchall()
    conn.close()

    result = [{'StudentName': name, 'DepartmentName': dept} for name, dept in rows]
    return jsonify(result)


@app.route('/departments', methods=['GET'])
def get_departments():
    """Return all departments with their IDs and names."""
    conn = getSqliteConnection()
    cursor = conn.cursor()
    cursor.execute('SELECT DepartmentId, DepartmentName FROM departments')
    rows = cursor.fetchall()
    conn.close()

    result = [{'DepartmentId': dept_id, 'DepartmentName': name} for dept_id, name in rows]
    return jsonify(result)


if __name__ == '__main__':
    app.run(debug=True)
