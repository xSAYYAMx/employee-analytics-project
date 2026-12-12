import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.managers import AnalyticsManager
from streamlit_app.utils.helpers import show_error

st.set_page_config(page_title="Executive Analytics", page_icon="📈", layout="wide")
st.title("📈 Executive Analytics Dashboard")
st.caption("Read-only analytics from employee_dw, employee_staging, and employee_oltp.")

# AnalyticsManager queries fully qualified tables across the three schemas.
# Its default connection only needs to reach the same MySQL server.
analytics = AnalyticsManager()

if st.button("Refresh dashboard", type="primary"):
    st.rerun()

try:
    trend = analytics.yearly_performance_trend()
    top_employees = analytics.top_employees_by_department(top_n=3)
    attrition = analytics.attrition_by_department()
    allocation = analytics.project_allocation_summary()

    total_reviews = sum(int(row.get("review_count", 0)) for row in trend)
    avg_scores = [float(row["avg_score"]) for row in trend if row.get("avg_score") is not None]
    overall_avg = round(sum(avg_scores) / len(avg_scores), 2) if avg_scores else 0

    total_employees = sum(int(row.get("employee_count", 0)) for row in attrition)
    total_attrition = sum(int(row.get("attrition_count", 0)) for row in attrition)
    attrition_pct = round(100 * total_attrition / total_employees, 2) if total_employees else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Performance reviews", f"{total_reviews:,}")
    c2.metric("Average performance score", f"{overall_avg:.2f}/5")
    c3.metric("Employees in staging", f"{total_employees:,}")
    c4.metric("Staging attrition rate", f"{attrition_pct:.2f}%")

    st.divider()
    left, right = st.columns(2)

    with left:
        st.subheader("Yearly performance trend")
        if trend:
            df = pd.DataFrame(trend)
            fig = px.line(
                df, x="calendar_year", y="avg_score", markers=True,
                hover_data=["review_count"],
                labels={"calendar_year": "Year", "avg_score": "Average score", "review_count": "Reviews"},
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No yearly review data found in the warehouse.")

    with right:
        st.subheader("Attrition by department")
        if attrition:
            df = pd.DataFrame(attrition)
            fig = px.bar(
                df, x="department_name", y="attrition_pct",
                hover_data=["employee_count", "attrition_count"],
                labels={"department_name": "Department", "attrition_pct": "Attrition (%)"},
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No staging attrition data found.")

    st.divider()
    left, right = st.columns(2)

    with left:
        st.subheader("Top employees by department")
        if top_employees:
            st.dataframe(pd.DataFrame(top_employees), use_container_width=True, hide_index=True)
        else:
            st.info("No performance facts are available to rank employees.")

    with right:
        st.subheader("Project allocation / bottlenecks")
        if allocation:
            df = pd.DataFrame(allocation)
            fig = px.bar(
                df, x="project_name", y="total_allocation_pct",
                color="status", hover_data=["assigned_employees"],
                labels={"project_name": "Project", "total_allocation_pct": "Total allocation (%)"},
            )
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No project allocation data found.")

    st.caption(
        "Note: attrition is calculated from employee_staging.staging_employees, "
        "because the supplied OLTP and warehouse schema do not contain an attrition field."
    )
except Exception as exc:
    show_error(exc)
    st.info(
        "Check that Phase 1, Phase 2 OLTP, and Phase 2 OLAP scripts have been run, "
        "and that the required stored procedures exist in employee_dw."
    )
