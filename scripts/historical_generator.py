
import pandas as pd
import random
from pathlib import Path
from datetime import datetime

# Reproducible random generation
random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "processed" / "synthetic_employees.csv"

OUTPUT_FILE = BASE_DIR / "data" / "processed" / "employee_history.csv"

# Historical simulation period
START_YEAR = 2022
END_YEAR = 2026

# Percentage of employees receiving historical changes
CHANGE_PERCENTAGE = 0.30


def load_employees():
    """Load synthesized employee data."""

    df = pd.read_csv(INPUT_FILE)

    print("Employee dataset loaded:", len(df))

    return df


def generate_employee_history(df):
    """Generate historical employee records using SCD Type 2."""

    historical_records = []

    for _, employee in df.iterrows():

        employee_id = employee["EmployeeNumber"]

        department = employee["Department"]
        job_role = employee["JobRole"]
        salary = employee["MonthlyIncome"]

        # Generate employee joining date
        start_date = datetime(
            random.randint(START_YEAR, END_YEAR - 1),
            random.randint(1, 12),
            1
        )

        # Decide whether employee will have historical changes
        has_changes = random.random() < CHANGE_PERCENTAGE

        # Generate possible change dates
        change_dates = []

        if has_changes:
            number_of_changes = random.randint(1, 3)

            for _ in range(number_of_changes):

                change_year = random.randint(
                    start_date.year + 1,
                    END_YEAR
                )

                change_month = random.randint(1, 12)

                change_dates.append(
                    datetime(change_year, change_month, 1)
                )

        change_dates = sorted(set(change_dates))

        # Generate employee versions
        for i, change_date in enumerate(change_dates):

            historical_records.append({
                "EmployeeNumber": employee_id,
                "Department": department,
                "JobRole": job_role,
                "MonthlyIncome": salary,
                "StartDate": start_date,
                "EndDate": change_date,
                "IsCurrent": 0
            })

            # Simulate employee changes
            change_type = random.choice(
                ["department", "role", "salary"]
            )

            if change_type == "department":

                departments = [
                    "Research & Development",
                    "Sales",
                    "Human Resources"
                ]

                department = random.choice(
                    [d for d in departments if d != department]
                )

            elif change_type == "role":

                job_roles = [
                    "Research Scientist",
                    "Laboratory Technician",
                    "Manufacturing Director",
                    "Healthcare Representative",
                    "Sales Executive",
                    "Manager",
                    "Human Resources"
                ]

                job_role = random.choice(
                    [r for r in job_roles if r != job_role]
                )

            elif change_type == "salary":

                salary = int(salary * random.uniform(1.05, 1.20))

            start_date = change_date

        # Add final current version
        historical_records.append({
            "EmployeeNumber": employee_id,
            "Department": department,
            "JobRole": job_role,
            "MonthlyIncome": salary,
            "StartDate": start_date,
            "EndDate": None,
            "IsCurrent": 1
        })

    history_df = pd.DataFrame(historical_records)

    return history_df


def save_history(df):
    """Save historical employee records."""

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(OUTPUT_FILE, index=False)

    print("\nHistorical dataset generated successfully!")
    print("Total historical records:", len(df))
    print("Unique employees:", df["EmployeeNumber"].nunique())
    print("Current records:", df["IsCurrent"].sum())
    print("Output:", OUTPUT_FILE)


def main():

    employees = load_employees()

    history_df = generate_employee_history(employees)

    save_history(history_df)


if __name__ == "__main__":
    main()
