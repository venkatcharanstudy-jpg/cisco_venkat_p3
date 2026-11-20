"""Custom exceptions for the College Management System."""


class CollegeManagementException(Exception):
    """Base exception for all application errors."""
    pass


class DepartmentNotFoundException(CollegeManagementException):
    """Raised when a department is not found."""
    pass


class StudentNotFoundException(CollegeManagementException):
    """Raised when a student is not found."""
    pass


class DepartmentNameAlreadyExistsException(CollegeManagementException):
    """Raised when trying to create a department with an existing name."""
    pass


class InvalidDepartmentException(CollegeManagementException):
    """Raised when department data is invalid."""
    pass


class InvalidStudentException(CollegeManagementException):
    """Raised when student data is invalid."""
    pass


class DatabaseException(CollegeManagementException):
    """Raised when a database operation fails."""
    pass
