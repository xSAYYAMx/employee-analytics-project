"""Domain entities for the OLTP employee analytics database."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Optional

from .exceptions import ValidationError


def _positive_id(value, field_name: str) -> int:
    try:
        value = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be an integer.") from exc
    if value <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return value


def _optional_date(value, field_name: str):
    if value is not None and not isinstance(value, date):
        raise ValidationError(f"{field_name} must be a datetime.date value or None.")
    return value


@dataclass
class Employee:
    employee_number: str
    first_name: str
    last_name: Optional[str] = None
    email: Optional[str] = None
    hire_date: Optional[date] = None
    department_id: Optional[int] = None
    job_role: Optional[str] = None
    salary: Optional[Decimal] = None
    employee_id: Optional[int] = None

    def __post_init__(self):
        self.employee_number = str(self.employee_number).strip()
        self.first_name = str(self.first_name).strip()
        if not self.employee_number or not self.first_name:
            raise ValidationError("Employee number and first name are required.")
        if self.email and "@" not in self.email:
            raise ValidationError("Please provide a valid email address.")
        if self.department_id is not None:
            self.department_id = _positive_id(self.department_id, "department_id")
        _optional_date(self.hire_date, "hire_date")
        if self.salary is not None:
            try:
                self.salary = Decimal(str(self.salary))
            except (InvalidOperation, ValueError) as exc:
                raise ValidationError("Salary must be a valid number.") from exc
            if self.salary < 0:
                raise ValidationError("Salary cannot be negative.")
        if self.employee_id is not None:
            self.employee_id = _positive_id(self.employee_id, "employee_id")

    @property
    def full_name(self) -> str:
        return " ".join(part for part in (self.first_name, self.last_name) if part)

    def to_record(self) -> dict:
        return {
            "employee_number": self.employee_number, "first_name": self.first_name,
            "last_name": self.last_name, "email": self.email, "hire_date": self.hire_date,
            "department_id": self.department_id, "job_role": self.job_role, "salary": self.salary,
        }


@dataclass
class Project:
    project_name: str
    description: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: str = "Active"
    project_id: Optional[int] = None

    def __post_init__(self):
        self.project_name = str(self.project_name).strip()
        if not self.project_name:
            raise ValidationError("Project name is required.")
        _optional_date(self.start_date, "start_date")
        _optional_date(self.end_date, "end_date")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("Project end date cannot be earlier than start date.")
        if self.project_id is not None:
            self.project_id = _positive_id(self.project_id, "project_id")
        if self.status not in {"Active", "Completed", "On Hold", "Cancelled"}:
            raise ValidationError("Status must be Active, Completed, On Hold, or Cancelled.")


@dataclass
class Review:
    employee_id: int
    reviewer_id: int
    review_date: date
    performance_score: Decimal
    performance_rating: str
    comments: Optional[str] = None
    review_id: Optional[int] = None

    def __post_init__(self):
        self.employee_id = _positive_id(self.employee_id, "employee_id")
        self.reviewer_id = _positive_id(self.reviewer_id, "reviewer_id")
        _optional_date(self.review_date, "review_date")
        if self.review_date is None:
            raise ValidationError("Review date is required.")
        try:
            self.performance_score = Decimal(str(self.performance_score))
        except (InvalidOperation, ValueError) as exc:
            raise ValidationError("Performance score must be numeric.") from exc
        if not Decimal("0") <= self.performance_score <= Decimal("5"):
            raise ValidationError("Performance score must be between 0 and 5.")
        if not self.performance_rating or not self.performance_rating.strip():
            raise ValidationError("Performance rating is required.")
        if self.review_id is not None:
            self.review_id = _positive_id(self.review_id, "review_id")
