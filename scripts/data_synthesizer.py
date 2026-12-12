
import pandas as pd
import numpy as np
from faker import Faker
from pathlib import Path

# Initialize Faker
fake = Faker()

# Set random seed for reproducibility
np.random.seed(42)
Faker.seed(42)

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "raw" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"

OUTPUT_FILE = BASE_DIR / "data" / "processed" / "synthetic_employees.csv"

# Target number of employees
TARGET_RECORDS = 100_000


def load_dataset():
    """Load the original IBM HR dataset."""

    df = pd.read_csv(INPUT_FILE)

    print("Original dataset loaded successfully!")
    print("Total records:", len(df))

    return df


def generate_synthetic_data(df, target_records):
    """Generate synthetic employee records."""

    # Randomly sample original employees
    synthetic_df = df.sample(
        n=target_records,
        replace=True,
        random_state=42
    ).reset_index(drop=True)

    # Generate unique employee IDs
    synthetic_df["EmployeeNumber"] = range(
        1, target_records + 1
    )

    # Generate employee names
    synthetic_df["EmployeeName"] = [
        fake.name() for _ in range(target_records)
    ]

    # Generate email addresses
    synthetic_df["Email"] = [
        f"employee{i}@example.com"
        for i in range(1, target_records + 1)
    ]

    return synthetic_df


def save_dataset(df):
    """Save generated data as CSV."""

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(OUTPUT_FILE, index=False)

    print("Synthetic dataset saved successfully!")
    print("Output file:", OUTPUT_FILE)


def main():

    original_df = load_dataset()

    synthetic_df = generate_synthetic_data(
        original_df,
        TARGET_RECORDS
    )

    save_dataset(synthetic_df)

    print("\nFinal dataset information:")
    print("Total employees:", len(synthetic_df))
    print("Total columns:", len(synthetic_df.columns))


if __name__ == "__main__":
    main()
