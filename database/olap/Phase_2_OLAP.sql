CREATE DATABASE IF NOT EXISTS employee_dw;
USE employee_dw;

CREATE TABLE IF NOT EXISTS Dim_Department (
    department_sk INT AUTO_INCREMENT PRIMARY KEY,
    department_id INT NOT NULL,
    department_name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS Dim_Employee (
    employee_sk INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    employee_number VARCHAR(20) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(100),
    department_name VARCHAR(100),
    job_role VARCHAR(100),
    salary DECIMAL(10,2),
    start_date DATE NOT NULL,
    end_date DATE DEFAULT NULL,
    is_current TINYINT NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS Dim_Project (
    project_sk INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT NOT NULL,
    project_name VARCHAR(100) NOT NULL,
    status VARCHAR(20),
    start_date DATE,
    end_date DATE
);

CREATE TABLE IF NOT EXISTS Dim_Date (
    date_sk INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    calendar_year INT NOT NULL,
    calendar_quarter INT NOT NULL,
    calendar_month INT NOT NULL,
    month_name VARCHAR(15) NOT NULL
);

CREATE TABLE IF NOT EXISTS Fact_PerformanceReviews (
    review_fact_sk INT AUTO_INCREMENT PRIMARY KEY,
    review_id INT NOT NULL,
    employee_sk INT NOT NULL,
    department_sk INT NOT NULL,
    project_sk INT NULL,
    date_sk INT NOT NULL,
    performance_score DECIMAL(3,1),
    performance_rating VARCHAR(20),
    CONSTRAINT fk_fact_emp FOREIGN KEY (employee_sk) REFERENCES Dim_Employee(employee_sk),
    CONSTRAINT fk_fact_dept FOREIGN KEY (department_sk) REFERENCES Dim_Department(department_sk),
    CONSTRAINT fk_fact_proj FOREIGN KEY (project_sk) REFERENCES Dim_Project(project_sk),
    CONSTRAINT fk_fact_date FOREIGN KEY (date_sk) REFERENCES Dim_Date(date_sk)
);

WITH OrderedHistory AS (
    SELECT
        EmployeeNumber,
        Department,
        JobRole,
        MonthlyIncome,
        StartDate,
        EndDate,
        IsCurrent,
        ROW_NUMBER() OVER (
            PARTITION BY EmployeeNumber
            ORDER BY StartDate ASC, IsCurrent ASC
        ) AS history_seq_num
    FROM employee_staging.staging_employee_history
)
SELECT *
FROM OrderedHistory
WHERE history_seq_num <= 3
LIMIT 20;

WITH RankedSalaries AS (
    SELECT
        EmployeeNumber,
        EmployeeName,
        Department,
        JobRole,
        MonthlyIncome,
        DENSE_RANK() OVER (
            PARTITION BY Department
            ORDER BY MonthlyIncome DESC
        ) AS dept_salary_rank
    FROM employee_staging.staging_employees
    WHERE MonthlyIncome IS NOT NULL
)
SELECT *
FROM RankedSalaries
WHERE dept_salary_rank <= 3
ORDER BY Department, dept_salary_rank, EmployeeNumber
LIMIT 20;

DROP PROCEDURE IF EXISTS sp_load_static_dimensions;

DELIMITER //

CREATE PROCEDURE sp_load_static_dimensions()
BEGIN
    -- 1. Load Dim_Department from OLTP departments (avoiding duplicates)
    INSERT INTO Dim_Department (department_id, department_name)
    SELECT d.department_id, d.department_name
    FROM employee_oltp.departments d
    WHERE NOT EXISTS (
        SELECT 1
        FROM Dim_Department dd
        WHERE dd.department_id = d.department_id
    );

    -- 2. Load Dim_Project from OLTP projects (avoiding duplicates)
    INSERT INTO Dim_Project (project_id, project_name, status, start_date, end_date)
    SELECT p.project_id, p.project_name, p.status, p.start_date, p.end_date
    FROM employee_oltp.projects p
    WHERE NOT EXISTS (
        SELECT 1
        FROM Dim_Project dp
        WHERE dp.project_id = p.project_id
    );

    -- 3. Populate Dim_Date from existing review/history/assignment dates
    INSERT IGNORE INTO Dim_Date (
        date_sk,
        full_date,
        calendar_year,
        calendar_quarter,
        calendar_month,
        month_name
    )
    SELECT DISTINCT
        CAST(DATE_FORMAT(dt, '%Y%m%d') AS UNSIGNED) AS date_sk,
        dt AS full_date,
        YEAR(dt) AS calendar_year,
        QUARTER(dt) AS calendar_quarter,
        MONTH(dt) AS calendar_month,
        MONTHNAME(dt) AS month_name
    FROM (
        SELECT review_date AS dt FROM employee_oltp.reviews WHERE review_date IS NOT NULL
        UNION
        SELECT StartDate AS dt FROM employee_staging.staging_employee_history WHERE StartDate IS NOT NULL
        UNION
        SELECT EndDate AS dt FROM employee_staging.staging_employee_history WHERE EndDate IS NOT NULL
    ) all_dates;
END //

DELIMITER ;

CALL sp_load_static_dimensions();

SELECT COUNT(*) AS dim_dept_cnt FROM Dim_Department;
SELECT COUNT(*) AS dim_proj_cnt FROM Dim_Project;
SELECT COUNT(*) AS dim_date_cnt FROM Dim_Date;

DROP PROCEDURE IF EXISTS sp_load_dim_employee_scd2;

DELIMITER //

CREATE PROCEDURE sp_load_dim_employee_scd2()
BEGIN
    -- Step 1: Close out active dimension rows when tracked attributes change in OLTP
    UPDATE Dim_Employee de
    JOIN employee_oltp.employees e
        ON CAST(e.employee_number AS CHAR(20)) = de.employee_number
    JOIN employee_oltp.departments d
        ON e.department_id = d.department_id
    SET
        de.end_date = CURDATE(),
        de.is_current = 0
    WHERE de.is_current = 1
      AND (
          COALESCE(de.department_name, '') <> COALESCE(d.department_name, '')
          OR COALESCE(de.job_role, '') <> COALESCE(e.job_role, '')
          OR COALESCE(de.salary, -1) <> COALESCE(e.salary, -1)
      );

    -- Step 2: Insert new current rows for brand-new employees or employees whose active row was closed
    INSERT INTO Dim_Employee (
        employee_id,
        employee_number,
        full_name,
        email,
        department_name,
        job_role,
        salary,
        start_date,
        end_date,
        is_current
    )
    SELECT
        e.employee_id,
        CAST(e.employee_number AS CHAR(20)),
        TRIM(CONCAT(COALESCE(e.first_name, ''), ' ', COALESCE(e.last_name, ''))),
        e.email,
        d.department_name,
        e.job_role,
        e.salary,
        CURDATE(),
        NULL,
        1
    FROM employee_oltp.employees e
    JOIN employee_oltp.departments d
        ON e.department_id = d.department_id
    WHERE NOT EXISTS (
        SELECT 1
        FROM Dim_Employee de_curr
        WHERE de_curr.employee_number = CAST(e.employee_number AS CHAR(20))
          AND de_curr.is_current = 1
    );
END //

DELIMITER ;

CALL sp_load_dim_employee_scd2();

SELECT COUNT(*) AS total_dim_emp_rows FROM Dim_Employee;
SELECT COUNT(*) AS current_dim_emp_rows FROM Dim_Employee WHERE is_current = 1;

CREATE INDEX idx_dim_emp_num_curr
    ON Dim_Employee (employee_number, is_current);
    
    
-- 1. Simulate a salary change in OLTP for employee_number = '1'
UPDATE employee_oltp.employees
SET salary = salary + 1500
WHERE employee_number = '1';

-- 2. Run SCD Type 2 ETL procedure
CALL sp_load_dim_employee_scd2();

-- 3. Inspect SCD Type 2 history for employee_number = '1'
SELECT
    employee_sk,
    employee_number,
    full_name,
    department_name,
    job_role,
    salary,
    start_date,
    end_date,
    is_current
FROM Dim_Employee
WHERE employee_number = '1'
ORDER BY employee_sk;

DROP PROCEDURE IF EXISTS sp_load_fact_performance_reviews;

DELIMITER //

CREATE PROCEDURE sp_load_fact_performance_reviews()
BEGIN
    INSERT INTO Fact_PerformanceReviews (
        review_id,
        employee_sk,
        department_sk,
        project_sk,
        date_sk,
        performance_score,
        performance_rating
    )
    SELECT
        r.review_id,
        de.employee_sk,
        dd.department_sk,
        dp.project_sk,
        dt.date_sk,
        r.performance_score,
        r.performance_rating
    FROM employee_oltp.reviews r
    JOIN employee_oltp.employees e
        ON r.employee_id = e.employee_id
    JOIN employee_oltp.departments d
        ON e.department_id = d.department_id
    JOIN Dim_Employee de
        ON CAST(e.employee_number AS CHAR(20)) = de.employee_number
       AND de.is_current = 1
    JOIN Dim_Department dd
        ON d.department_id = dd.department_id
    JOIN Dim_Date dt
        ON dt.full_date = COALESCE(r.review_date, CURDATE())
    LEFT JOIN employee_oltp.assignments a
        ON a.employee_id = e.employee_id
    LEFT JOIN Dim_Project dp
        ON a.project_id = dp.project_id
    WHERE NOT EXISTS (
        SELECT 1
        FROM Fact_PerformanceReviews fpr
        WHERE fpr.review_id = r.review_id
    );
END //

DELIMITER ;

CALL sp_load_fact_performance_reviews();

SELECT COUNT(*) AS fact_reviews_cnt FROM Fact_PerformanceReviews;
SELECT * FROM Fact_PerformanceReviews LIMIT 5;