"""Object-oriented application layer for Employee Analytics."""

from .db_manager import DatabaseConnection
from .entities import Employee, Project, Review
from .managers import EmployeeManager, ProjectManager, ReviewManager, AnalyticsManager

__all__ = [
    "DatabaseConnection", "Employee", "Project", "Review",
    "EmployeeManager", "ProjectManager", "ReviewManager", "AnalyticsManager",
]
