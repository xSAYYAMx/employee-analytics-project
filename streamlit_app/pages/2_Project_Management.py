import sys
from pathlib import Path
from datetime import date
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.entities import Project
from app.managers import EmployeeManager, ProjectManager
from streamlit_app.utils.helpers import show_error, employee_label, get_connection

st.set_page_config(page_title="Project Management", page_icon="📁", layout="wide")
st.title("📁 Project Management")
st.caption("Create projects and manage employee allocations.")

projects = ProjectManager()
employees = EmployeeManager()

tab_create, tab_list, tab_assign = st.tabs(["Create project", "View projects", "Assign employee"])

with tab_create:
    with st.form("create_project_form", clear_on_submit=True):
        project_name = st.text_input("Project name *")
        description = st.text_area("Description")
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start date", value=date.today())
        with col2:
            end_date = st.date_input("End date (optional)", value=None)
        status = st.selectbox("Status", ["Active", "Completed", "On Hold", "Cancelled"])
        submitted = st.form_submit_button("Create project", type="primary")
    if submitted:
        try:
            if not project_name.strip():
                st.warning("Project name is required.")
            else:
                project = Project(
                    project_name=project_name.strip(),
                    description=description.strip() or None,
                    start_date=start_date,
                    end_date=end_date,
                    status=status,
                )
                project_id = projects.create_project(project)
                st.success(f"Project created successfully. Project ID: {project_id}")
                # Add the new project to the warehouse project dimension.
                conn = get_connection()
                cur = conn.cursor()
                try:
                    cur.execute("CALL employee_dw.sp_load_static_dimensions()")
                    while cur.nextset():
                        pass
                    conn.commit()
                finally:
                    cur.close()
                    conn.close()
        except Exception as exc:
            show_error(exc)

with tab_list:
    selected_status = st.selectbox("Filter by status", ["All", "Active", "Completed", "On Hold", "Cancelled"])
    if st.button("Load projects"):
        try:
            rows = projects.list_projects(None if selected_status == "All" else selected_status)
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            allocations = projects.list_assignments()
            with st.expander("Current employee assignments"):
                st.dataframe(pd.DataFrame(allocations), use_container_width=True, hide_index=True)
        except Exception as exc:
            show_error(exc)

with tab_assign:
    try:
        employee_rows = employees.list_employees(limit=1000)
        project_rows = projects.list_projects()
        if employee_rows and project_rows:
            employee_options = {employee_label(e): e for e in employee_rows}
            project_options = {p["project_name"]: p for p in project_rows}
            with st.form("assign_employee_form"):
                employee_choice = st.selectbox("Employee", list(employee_options.keys()))
                project_choice = st.selectbox("Project", list(project_options.keys()))
                allocation = st.number_input("Allocation percentage", min_value=0.1, max_value=100.0, value=50.0, step=5.0)
                assigned_date = st.date_input("Assigned date", value=date.today())
                end_date = st.date_input("Assignment end date (optional)", value=None)
                assign = st.form_submit_button("Assign employee", type="primary")
            if assign:
                try:
                    employee_id = employee_options[employee_choice]["employee_id"]
                    project_id = project_options[project_choice]["project_id"]
                    assignment_id = projects.assign_employee(
                        employee_id,
                        project_id,
                        allocation_percentage=allocation,
                        assigned_date=assigned_date,
                        end_date=end_date,
                    )
                    st.success(f"Assignment saved. Assignment ID: {assignment_id}")
                except Exception as exc:
                    show_error(exc)
        else:
            st.info("Create or load at least one employee and one project before assigning.")
    except Exception as exc:
        show_error(exc)
