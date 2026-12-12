import os
from pathlib import Path
from datetime import date

import mysql.connector
import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    """Create a short-lived MySQL connection using the project's .env settings."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database="employee_oltp",
        connection_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
    )


def sync_employee_to_warehouse():
    """
    Refresh static dimensions and run the existing SCD Type 2 procedure.
    Call after an employee is created or a tracked employee field changes.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("CALL employee_dw.sp_load_static_dimensions()")
        while cursor.nextset():
            pass
        cursor.execute("CALL employee_dw.sp_load_dim_employee_scd2()")
        while cursor.nextset():
            pass
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def refresh_review_fact():
    """Load the review date into Dim_Date and insert any new review facts."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("CALL employee_dw.sp_load_static_dimensions()")
        while cursor.nextset():
            pass
        cursor.execute("CALL employee_dw.sp_load_fact_performance_reviews()")
        while cursor.nextset():
            pass
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def show_error(exc):
    st.error(str(exc))


def employee_label(employee):
    return (
        f"{employee['employee_number']} — "
        f"{employee.get('first_name', '')} {employee.get('last_name') or ''}".strip()
    )


def safe_date(value):
    return value if isinstance(value, date) else None
