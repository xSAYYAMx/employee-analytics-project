
from datetime import date
import uuid

from app import (
    Employee,
    EmployeeManager,
    Project,
    ProjectManager,
    Review,
    ReviewManager,
    DatabaseConnection
)

print("\n========== PHASE 3 TESTING ==========\n")

# TEST 1: Singleton
print("TEST 1: Database Singleton")

db1 = DatabaseConnection()
db2 = DatabaseConnection()

assert db1 is db2
print("PASS: Both objects refer to the same instance.\n")


# TEST 2: Employee Creation
print("TEST 2: Employee Creation")

employees = EmployeeManager()

employee = Employee(
    employee_number=f"TEST{uuid.uuid4().hex[:8]}",
    first_name="Asha",
    last_name="Rao",
    email=f"asha_{uuid.uuid4().hex[:8]}@example.com",
    hire_date=date.today(),
    department_id=1,
    job_role="Data Analyst",
    salary=65000
)

employee_id = employees.create_employee(employee)

assert employee_id is not None
print("PASS: Employee created. ID:", employee_id)


# TEST 3: Employee Retrieval
print("\nTEST 3: Employee Retrieval")

retrieved = employees.get_employee(employee_id)

assert retrieved is not None
print("PASS: Employee retrieved:", retrieved)


# TEST 4: Employee Update
print("\nTEST 4: Employee Update")

employees.update_employee(
    employee_id,
    salary=75000,
    job_role="Senior Data Analyst"
)

updated = employees.get_employee(employee_id)

print("Updated employee:", updated)
print("PASS: Employee update executed.")


# TEST 5: Project Creation
print("\nTEST 5: Project Creation")

projects = ProjectManager()

project = Project(
    project_name=f"Test Project {uuid.uuid4().hex[:6]}",
    status="Active"
)

project_id = projects.create_project(project)

assert project_id is not None
print("PASS: Project created:", project_id)


# TEST 6: Employee Assignment
print("\nTEST 6: Project Assignment")

projects.assign_employee(
    employee_id,
    project_id,
    allocation_percentage=50
)

print("PASS: Employee assigned to project.")


# TEST 7: Project Retrieval
print("\nTEST 7: Project Retrieval")

project_result = projects.get_project(project_id)

assert project_result is not None
print("PASS: Project retrieved:", project_result)


# TEST 8: Review Creation
print("\nTEST 8: Review Creation")

reviews = ReviewManager()

review = Review(
    employee_id=employee_id,
    reviewer_id=employee_id,
    review_date=date.today(),
    performance_score=4.2,
    performance_rating="Exceeds Expectations"
)

review_id = reviews.create_review(review)

assert review_id is not None
print("PASS: Review created:", review_id)


print("\n========== TESTING COMPLETED ==========")
