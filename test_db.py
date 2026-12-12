
'''from app.db_manager import DatabaseConnection

try:
    db = DatabaseConnection()

    if db.test_connection():
        print("Successfully connected to MySQL!")

    with db.connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SHOW DATABASES")

        print("\nAvailable databases:")

        for database in cursor.fetchall():
            print(database[0])

        cursor.close()

except Exception as e:
    print("Database connection failed!")
    print("Error:", e)'''

from datetime import date
from app import Employee, EmployeeManager, Project, ProjectManager, Review, ReviewManager

# EmployeeManager reads the DB settings from environment variables.
employees = EmployeeManager()
new_employee = Employee(
    employee_number="100007", first_name="Asha", last_name="Rao",
    email="asha.rao@example.com", hire_date=date.today(),
    department_id=1, job_role="Data Analyst", salary=65000
)
new_id = employees.create_employee(new_employee)
print(employees.get_employee(new_id))

projects = ProjectManager()
project_id = projects.create_project(Project(project_name="HR Data Quality", status="Active"))
projects.assign_employee(new_id, project_id, allocation_percentage=50)

reviews = ReviewManager()
review_id = reviews.create_review(Review(
    employee_id=new_id, reviewer_id=new_id, review_date=date.today(),
    performance_score=4.2, performance_rating="Exceeds Expectations"
))

# Update employee
employees.update_employee(
    new_id,
    salary=75000,
    job_role="Senior Data Analyst"
)

print(employees.get_employee(new_id))

print(projects.get_project(project_id))

projects.update_project(
    project_id,
    status="Completed"
)
from app import DatabaseConnection

db1 = DatabaseConnection()
db2 = DatabaseConnection()

print(db1 is db2)
'''## Analytics examples


from app import AnalyticsManager
analytics = AnalyticsManager()
print(analytics.yearly_performance_trend())
print(analytics.top_employees_by_department(top_n=3))
print(analytics.attrition_by_department())
print(analytics.project_allocation_summary())'''

