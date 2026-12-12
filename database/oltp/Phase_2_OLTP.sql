CREATE DATABASE employee_oltp;

USE employee_oltp;

CREATE TABLE IF NOT EXISTS departments (
    department_id INT PRIMARY KEY AUTO_INCREMENT,
    department_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_number VARCHAR(20) NOT NULL UNIQUE,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50),
    email VARCHAR(100) UNIQUE,
    hire_date DATE,
    department_id INT,
    job_role VARCHAR(100),
    salary DECIMAL(10,2),
    CONSTRAINT fk_employees_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

CREATE TABLE IF NOT EXISTS projects (
    project_id INT AUTO_INCREMENT PRIMARY KEY,
    project_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    start_date DATE,
    end_date DATE DEFAULT NULL,
    status VARCHAR(20) DEFAULT 'Active'
);

CREATE TABLE IF NOT EXISTS assignments (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    project_id INT NOT NULL,
    assigned_date DATE,
    end_date DATE DEFAULT NULL,
    allocation_percentage DECIMAL(5,2),
    CONSTRAINT fk_assignments_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_assignments_project
        FOREIGN KEY (project_id) REFERENCES projects(project_id)
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    reviewer_id INT NOT NULL,
    review_date DATE,
    performance_score DECIMAL(3,1),
    performance_rating VARCHAR(20),
    comments TEXT,
    CONSTRAINT fk_reviews_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
	CONSTRAINT fk_reviews_reviewer
        FOREIGN KEY (reviewer_id) REFERENCES employees(employee_id)
);

INSERT IGNORE INTO departments (department_name)
SELECT DISTINCT TRIM(Department)
FROM employee_staging.staging_employees
WHERE Department IS NOT NULL
  AND TRIM(Department) <> '';

INSERT IGNORE INTO employees (
    employee_number,
    first_name,
    last_name,
    email,
    hire_date,
    department_id,
    job_role,
    salary
)
SELECT
    CAST(s.EmployeeNumber AS CHAR(20)),
    TRIM(SUBSTRING_INDEX(COALESCE(NULLIF(TRIM(s.EmployeeName), ''), 'Unknown'), ' ', 1)),
    CASE
        WHEN INSTR(TRIM(COALESCE(s.EmployeeName, '')), ' ') > 0
            THEN NULLIF(TRIM(SUBSTRING(TRIM(s.EmployeeName), INSTR(TRIM(s.EmployeeName), ' ') + 1)), '')
        ELSE NULL
    END,
    NULLIF(TRIM(s.Email), ''),
    CASE
        WHEN s.YearsAtCompany IS NOT NULL
            THEN DATE_SUB(CURDATE(), INTERVAL s.YearsAtCompany YEAR)
        ELSE NULL
    END,
    d.department_id,
    TRIM(s.JobRole),
    CAST(s.MonthlyIncome AS DECIMAL(10,2))
FROM employee_staging.staging_employees s
JOIN departments d
    ON TRIM(s.Department) = d.department_name
WHERE s.EmployeeNumber IS NOT NULL;

SELECT COUNT(*) AS oltp_employees_cnt FROM employees;

INSERT IGNORE INTO projects (project_name, description, start_date, end_date, status)
VALUES
    ('Cloud Data Warehouse Migration', 'Migrate legacy HR and performance data to centralized warehouse', '2025-01-15', NULL, 'Active'),
    ('Sales Territory Optimization', 'Realign regional sales coverage and quota tracking', '2025-02-01', NULL, 'Active'),
    ('R&D Lab Automation', 'Streamline research workflows and reporting pipelines', '2024-09-01', '2025-06-30', 'Completed');

SELECT COUNT(*) AS projects_cnt FROM projects;

INSERT INTO assignments (employee_id, project_id, assigned_date, end_date, allocation_percentage)
SELECT
    e.employee_id,
    p.project_id,
    CURDATE(),
    NULL,
    50.00
FROM employees e
JOIN projects p ON p.project_name = 'Cloud Data Warehouse Migration'
LIMIT 25;

SELECT COUNT(*) AS assignments_cnt FROM assignments;

INSERT INTO reviews (employee_id, reviewer_id, review_date, performance_score, performance_rating, comments)
SELECT
    e.employee_id,
    e.employee_id,
    CURDATE(),
    4.2,
    'Exceeds Expectations',
    'Initial baseline review seeded from staging data'
FROM employees e
LIMIT 25;

SELECT COUNT(*) AS reviews_cnt FROM reviews;