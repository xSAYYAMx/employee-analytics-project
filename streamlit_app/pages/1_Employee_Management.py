import sys
from pathlib import Path
from datetime import date
from decimal import Decimal

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.entities import Employee
from app.managers import EmployeeManager
from streamlit_app.utils.helpers import sync_employee_to_warehouse, show_error, employee_label

st.set_page_config(page_title="Employee Management", page_icon="👥", layout="wide")
st.title("👥 Employee Management")
st.caption("Create, view, update, and delete employee records in employee_oltp.")

employees = EmployeeManager()

try:
    departments = employees.list_departments()
    department_names = {d["department_name"]: d["department_id"] for d in departments}
    department_options = list(department_names.keys())
except Exception as exc:
    show_error(exc)
    st.stop()

tab_add, tab_view, tab_update, tab_delete = st.tabs(
    ["Add employee", "View employees", "Update employee", "Delete employee"]
)

with tab_add:
    st.subheader("Onboard a new employee")
    with st.form("add_employee_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            employee_number = st.text_input("Employee number *")
            first_name = st.text_input("First name *")
            last_name = st.text_input("Last name")
            email = st.text_input("Email")
        with col2:
            hire_date = st.date_input("Hire date", value=date.today())
            department = st.selectbox("Department", department_options)
            job_role = st.text_input("Job role")
            salary = st.number_input("Salary", min_value=0.0, step=1000.0, format="%.2f")
        submitted = st.form_submit_button("Create employee", type="primary")

    if submitted:
        try:
            if not employee_number.strip() or not first_name.strip():
                st.warning("Employee number and first name are required.")
            else:
                emp = Employee(
                    employee_number=employee_number.strip(),
                    first_name=first_name.strip(),
                    last_name=last_name.strip() or None,
                    email=email.strip() or None,
                    hire_date=hire_date,
                    department_id=department_names[department],
                    job_role=job_role.strip() or None,
                    salary=Decimal(str(salary)),
                )
                new_id = employees.create_employee(emp)
                try:
                    sync_employee_to_warehouse()
                    st.success(f"Employee created (ID: {new_id}) and warehouse dimension synchronized.")
                except Exception as sync_exc:
                    st.warning(f"Employee created (ID: {new_id}), but warehouse synchronization failed: {sync_exc}")
        except Exception as exc:
            show_error(exc)

with tab_view:
    st.subheader("Employee directory")
    limit = st.number_input("Maximum rows", min_value=1, max_value=1000, value=100, step=25)
    if st.button("Load employees"):
        try:
            rows = employees.list_employees(limit=int(limit))
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        except Exception as exc:
            show_error(exc)

with tab_update:
    st.subheader("Update employee details")
    try:
        employee_rows = employees.list_employees(limit=1000)
        if employee_rows:
            employee_map = {employee_label(e): e for e in employee_rows}
            selected_label = st.selectbox("Select employee", list(employee_map.keys()), key="update_employee")
            selected = employee_map[selected_label]
            with st.form("update_employee_form"):
                col1, col2 = st.columns(2)
                with col1:
                    upd_first = st.text_input("First name", value=selected.get("first_name") or "")
                    upd_last = st.text_input("Last name", value=selected.get("last_name") or "")
                    upd_email = st.text_input("Email", value=selected.get("email") or "")
                with col2:
                    dept_names = list(department_names.keys())
                    current_dept = next(
                        (name for name, did in department_names.items()
                         if did == selected.get("department_id")),
                        dept_names[0] if dept_names else None
                    )
                    upd_dept = st.selectbox(
                        "Department",
                        dept_names,
                        index=dept_names.index(current_dept) if current_dept in dept_names else 0,
                    )
                    upd_role = st.text_input("Job role", value=selected.get("job_role") or "")
                    upd_salary = st.number_input(
                        "Salary",
                        min_value=0.0,
                        value=float(selected.get("salary") or 0),
                        step=1000.0,
                    )
                save = st.form_submit_button("Save changes", type="primary")
            if save:
                try:
                    employees.update_employee(
                        selected["employee_id"],
                        first_name=upd_first.strip(),
                        last_name=upd_last.strip() or None,
                        email=upd_email.strip() or None,
                        department_id=department_names[upd_dept],
                        job_role=upd_role.strip() or None,
                        salary=Decimal(str(upd_salary)),
                    )
                    try:
                        sync_employee_to_warehouse()
                        st.success("Employee updated and SCD Type 2 warehouse history synchronized.")
                    except Exception as sync_exc:
                        st.warning(f"Employee updated, but warehouse synchronization failed: {sync_exc}")
                except Exception as exc:
                    show_error(exc)
        else:
            st.info("No employees found.")
    except Exception as exc:
        show_error(exc)

with tab_delete:
    st.subheader("Delete employee")
    st.warning("Deleting an employee may be blocked when assignments or reviews reference that employee.")
    try:
        employee_rows = employees.list_employees(limit=1000)
        if employee_rows:
            delete_map = {employee_label(e): e for e in employee_rows}
            delete_label = st.selectbox("Employee to delete", list(delete_map.keys()), key="delete_employee")
            confirm = st.checkbox("I understand this permanently deletes the OLTP employee record.")
            if st.button("Delete selected employee", type="primary", disabled=not confirm):
                try:
                    result = employees.delete_employee(delete_map[delete_label]["employee_id"])
                    st.success(f"Delete operation completed. Affected rows: {result}")
                except Exception as exc:
                    show_error(exc)
        else:
            st.info("No employees found.")
    except Exception as exc:
        show_error(exc)
