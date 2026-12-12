"""Data Access Layer managers for OLTP and OLAP operations."""

from decimal import Decimal
from typing import Optional

from .db_manager import DatabaseConnection
from .entities import Employee, Project, Review
from .exceptions import DatabaseOperationError, ValidationError


class BaseManager(DatabaseConnection):
    """Shared DAL base class. Inherits connection lifecycle from DatabaseConnection."""

    def __init__(self, config: Optional[dict] = None):
        # DatabaseConnection is singleton; manager objects themselves are not.
        super().__init__(config)

    def _run(self, sql: str, params: tuple = (), fetch: bool = False, many: bool = False):
        """Execute one parameterized statement with cleanup and error translation."""
        try:
            with self.connection(commit=not fetch) as conn:
                cursor = conn.cursor(dictionary=True)
                try:
                    cursor.execute(sql, params)
                    if fetch:
                        return cursor.fetchall()
                    return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
                finally:
                    cursor.close()
        except (ValidationError, DatabaseOperationError):
            raise
        except Exception as exc:
            raise DatabaseOperationError(f"Database operation failed: {exc}") from exc


class EmployeeManager(BaseManager):
    """CRUD operations for employee_oltp.employees."""

    def create_employee(self, employee: Employee) -> int:
        if not isinstance(employee, Employee):
            raise ValidationError("create_employee expects an Employee object.")
        sql = ("INSERT INTO employees (employee_number, first_name, last_name, email, hire_date, "
               "department_id, job_role, salary) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)")
        employee.employee_id = self._run(sql, tuple(employee.to_record().values()))
        return employee.employee_id

    def get_employee(self, employee_id: int) -> Optional[dict]:
        rows = self._run("SELECT * FROM employees WHERE employee_id = %s", (employee_id,), fetch=True)
        return rows[0] if rows else None

    def get_employee_by_number(self, employee_number: str) -> Optional[dict]:
        rows = self._run("SELECT * FROM employees WHERE employee_number = %s", (str(employee_number),), fetch=True)
        return rows[0] if rows else None

    def list_employees(self, limit: int = 100, offset: int = 0) -> list:
        if limit <= 0 or offset < 0:
            raise ValidationError("Limit must be positive and offset cannot be negative.")
        return self._run("SELECT * FROM employees ORDER BY employee_id LIMIT %s OFFSET %s", (limit, offset), fetch=True)

    def update_employee(self, employee_id: int, **fields) -> int:
        allowed = {"first_name", "last_name", "email", "hire_date", "department_id", "job_role", "salary"}
        if not fields or set(fields) - allowed:
            raise ValidationError(f"Provide valid fields to update: {', '.join(sorted(allowed))}.")
        if "email" in fields and fields["email"] and "@" not in fields["email"]:
            raise ValidationError("Please provide a valid email address.")
        if "salary" in fields and fields["salary"] is not None and Decimal(str(fields["salary"])) < 0:
            raise ValidationError("Salary cannot be negative.")
        if "department_id" in fields and fields["department_id"] is not None:
            fields["department_id"] = int(fields["department_id"])
        assignments = ", ".join(f"{column} = %s" for column in fields)
        return self._run(f"UPDATE employees SET {assignments} WHERE employee_id = %s", (*fields.values(), employee_id))

    def delete_employee(self, employee_id: int) -> int:
        return self._run("DELETE FROM employees WHERE employee_id = %s", (employee_id,))

    def list_departments(self) -> list:
        return self._run("SELECT department_id, department_name FROM departments ORDER BY department_name", fetch=True)


class ProjectManager(BaseManager):
    """CRUD operations for projects and employee-project assignments."""

    def create_project(self, project: Project) -> int:
        if not isinstance(project, Project):
            raise ValidationError("create_project expects a Project object.")
        sql = ("INSERT INTO projects (project_name, description, start_date, end_date, status) "
               "VALUES (%s,%s,%s,%s,%s)")
        params = (project.project_name, project.description, project.start_date, project.end_date, project.status)
        project.project_id = self._run(sql, params)
        return project.project_id

    def get_project(self, project_id: int) -> Optional[dict]:
        rows = self._run("SELECT * FROM projects WHERE project_id = %s", (project_id,), fetch=True)
        return rows[0] if rows else None

    def list_projects(self, status: Optional[str] = None) -> list:
        if status:
            return self._run("SELECT * FROM projects WHERE status = %s ORDER BY start_date DESC", (status,), fetch=True)
        return self._run("SELECT * FROM projects ORDER BY start_date DESC", fetch=True)

    def update_project(self, project_id: int, **fields) -> int:
        allowed = {"project_name", "description", "start_date", "end_date", "status"}
        if not fields or set(fields) - allowed:
            raise ValidationError(f"Provide valid project fields: {', '.join(sorted(allowed))}.")
        assignments = ", ".join(f"{column} = %s" for column in fields)
        return self._run(f"UPDATE projects SET {assignments} WHERE project_id = %s", (*fields.values(), project_id))

    def delete_project(self, project_id: int) -> int:
        return self._run("DELETE FROM projects WHERE project_id = %s", (project_id,))

    def assign_employee(self, employee_id: int, project_id: int, allocation_percentage: float = 100.0, assigned_date=None, end_date=None) -> int:
        if not 0 < float(allocation_percentage) <= 100:
            raise ValidationError("Allocation percentage must be greater than 0 and at most 100.")
        sql = ("INSERT INTO assignments (employee_id, project_id, assigned_date, end_date, allocation_percentage) "
               "VALUES (%s,%s,COALESCE(%s,CURDATE()),%s,%s)")
        return self._run(sql, (employee_id, project_id, assigned_date, end_date, allocation_percentage))

    def list_assignments(self, employee_id: Optional[int] = None) -> list:
        sql = ("SELECT a.*, e.employee_number, CONCAT(e.first_name, ' ', COALESCE(e.last_name,'')) AS employee_name, "
               "p.project_name FROM assignments a JOIN employees e ON a.employee_id=e.employee_id "
               "JOIN projects p ON a.project_id=p.project_id")
        if employee_id is not None:
            return self._run(sql + " WHERE a.employee_id=%s ORDER BY a.assigned_date DESC", (employee_id,), fetch=True)
        return self._run(sql + " ORDER BY a.assigned_date DESC", fetch=True)


class ReviewManager(BaseManager):
    """CRUD operations for performance reviews."""

    def create_review(self, review: Review) -> int:
        if not isinstance(review, Review):
            raise ValidationError("create_review expects a Review object.")
        sql = ("INSERT INTO reviews (employee_id, reviewer_id, review_date, performance_score, "
               "performance_rating, comments) VALUES (%s,%s,%s,%s,%s,%s)")
        params = (review.employee_id, review.reviewer_id, review.review_date, review.performance_score, review.performance_rating, review.comments)
        review.review_id = self._run(sql, params)
        return review.review_id

    def get_review(self, review_id: int) -> Optional[dict]:
        rows = self._run("SELECT * FROM reviews WHERE review_id=%s", (review_id,), fetch=True)
        return rows[0] if rows else None

    def list_reviews(self, employee_id: Optional[int] = None, limit: int = 100) -> list:
        if limit <= 0:
            raise ValidationError("Limit must be positive.")
        sql = ("SELECT r.*, CONCAT(e.first_name,' ',COALESCE(e.last_name,'')) AS employee_name, "
               "CONCAT(rv.first_name,' ',COALESCE(rv.last_name,'')) AS reviewer_name "
               "FROM reviews r JOIN employees e ON r.employee_id=e.employee_id "
               "JOIN employees rv ON r.reviewer_id=rv.employee_id")
        if employee_id is not None:
            return self._run(sql + " WHERE r.employee_id=%s ORDER BY r.review_date DESC LIMIT %s", (employee_id, limit), fetch=True)
        return self._run(sql + " ORDER BY r.review_date DESC LIMIT %s", (limit,), fetch=True)

    def update_review(self, review_id: int, **fields) -> int:
        allowed = {"review_date", "performance_score", "performance_rating", "comments", "reviewer_id"}
        if not fields or set(fields) - allowed:
            raise ValidationError(f"Provide valid review fields: {', '.join(sorted(allowed))}.")
        if "performance_score" in fields and not 0 <= Decimal(str(fields["performance_score"])) <= 5:
            raise ValidationError("Performance score must be between 0 and 5.")
        assignments = ", ".join(f"{column} = %s" for column in fields)
        return self._run(f"UPDATE reviews SET {assignments} WHERE review_id=%s", (*fields.values(), review_id))

    def delete_review(self, review_id: int) -> int:
        return self._run("DELETE FROM reviews WHERE review_id=%s", (review_id,))


class AnalyticsManager(BaseManager):
    """Read-only analytical queries against the existing employee_dw schema."""

    def yearly_performance_trend(self) -> list:
        sql = ("SELECT d.calendar_year, ROUND(AVG(f.performance_score),2) AS avg_score, "
               "COUNT(*) AS review_count FROM employee_dw.Fact_PerformanceReviews f "
               "JOIN employee_dw.Dim_Date d ON f.date_sk=d.date_sk "
               "GROUP BY d.calendar_year ORDER BY d.calendar_year")
        return self._run(sql, fetch=True)

    def top_employees_by_department(self, top_n: int = 3) -> list:
        if top_n <= 0:
            raise ValidationError("top_n must be positive.")
        sql = ("WITH employee_scores AS (SELECT de.employee_number, de.full_name, dd.department_name, "
               "ROUND(AVG(f.performance_score),2) AS avg_score FROM employee_dw.Fact_PerformanceReviews f "
               "JOIN employee_dw.Dim_Employee de ON f.employee_sk=de.employee_sk "
               "JOIN employee_dw.Dim_Department dd ON f.department_sk=dd.department_sk "
               "GROUP BY de.employee_number,de.full_name,dd.department_name), ranked AS ("
               "SELECT *, DENSE_RANK() OVER (PARTITION BY department_name ORDER BY avg_score DESC) AS dept_rank "
               "FROM employee_scores) SELECT * FROM ranked WHERE dept_rank <= %s "
               "ORDER BY department_name,dept_rank,full_name")
        return self._run(sql, (top_n,), fetch=True)

    def attrition_by_department(self) -> list:
        """Attrition is in staging_employees in the supplied SQL, not in the OLTP/DW tables."""
        sql = ("SELECT Department AS department_name, COUNT(*) AS employee_count, "
               "SUM(CASE WHEN Attrition='Yes' THEN 1 ELSE 0 END) AS attrition_count, "
               "ROUND(100.0*SUM(CASE WHEN Attrition='Yes' THEN 1 ELSE 0 END)/COUNT(*),2) AS attrition_pct "
               "FROM employee_staging.staging_employees GROUP BY Department ORDER BY attrition_pct DESC")
        return self._run(sql, fetch=True)

    def project_allocation_summary(self) -> list:
        sql = ("SELECT p.project_id,p.project_name,p.status,COUNT(a.assignment_id) AS assigned_employees, "
               "ROUND(COALESCE(SUM(a.allocation_percentage),0),2) AS total_allocation_pct "
               "FROM employee_oltp.projects p LEFT JOIN employee_oltp.assignments a ON p.project_id=a.project_id "
               "GROUP BY p.project_id,p.project_name,p.status ORDER BY assigned_employees DESC")
        return self._run(sql, fetch=True)
