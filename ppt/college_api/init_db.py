from connection import getSqliteConnection

DEPARTMENTS = [
    (1, 'Computer Science'),
    (2, 'Electrical Engineering'),
    (3, 'Mechanical Engineering'),
    (4, 'Mathematics'),
    (5, 'Physics'),
]

STUDENTS = [
    (101, 'Alice Johnson', 1),
    (102, 'Bob Smith', 2),
    (103, 'Carol Lee', 3),
    (104, 'David Brown', 4),
    (105, 'Emily White', 5),
]


def init_db():
    """Recreate the departments and students tables and seed them with sample data."""
    conn = getSqliteConnection()
    cursor = conn.cursor()

    cursor.execute('DROP TABLE IF EXISTS students')
    cursor.execute('DROP TABLE IF EXISTS departments')

    cursor.execute('''
        CREATE TABLE departments (
            DepartmentId INTEGER PRIMARY KEY,
            DepartmentName TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE students (
            StudentId INTEGER PRIMARY KEY,
            StudentName TEXT NOT NULL,
            DepartmentId INTEGER,
            FOREIGN KEY (DepartmentId) REFERENCES departments (DepartmentId)
        )
    ''')

    cursor.executemany('INSERT INTO departments (DepartmentId, DepartmentName) VALUES (?, ?)', DEPARTMENTS)
    departments_inserted = cursor.rowcount
    cursor.executemany('INSERT INTO students (StudentId, StudentName, DepartmentId) VALUES (?, ?, ?)', STUDENTS)
    students_inserted = cursor.rowcount

    conn.commit()
    conn.close()

    print(f'Inserted {departments_inserted} rows into departments')
    print(f'Inserted {students_inserted} rows into students')


if __name__ == '__main__':
    init_db()
