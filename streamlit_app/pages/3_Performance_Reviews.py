import sys
from pathlib import Path
from datetime import date
from decimal import Decimal

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.entities import Review
from app.managers import EmployeeManager, ReviewManager
from streamlit_app.utils.helpers import refresh_review_fact, show_error, employee_label

st.set_page_config(page_title="Performance Reviews", page_icon="⭐", layout="wide")
st.title("⭐ Performance Reviews")
st.caption("Record performance reviews in OLTP and load them into the warehouse fact table.")

employees = EmployeeManager()
reviews = ReviewManager()

try:
    employee_rows = employees.list_employees(limit=1000)
except Exception as exc:
    show_error(exc)
    st.stop()

if not employee_rows:
    st.info("Add employees before creating performance reviews.")
    st.stop()

employee_options = {employee_label(e): e for e in employee_rows}

tab_add, tab_view = st.tabs(["Add review", "View reviews"])

with tab_add:
    with st.form("add_review_form", clear_on_submit=True):
        employee_choice = st.selectbox("Employee being reviewed", list(employee_options.keys()))
        reviewer_choice = st.selectbox("Reviewer", list(employee_options.keys()))
        review_date = st.date_input("Review date", value=date.today())
        score = st.slider("Performance score", min_value=0.0, max_value=5.0, value=4.0, step=0.1)
        rating = st.selectbox(
            "Performance rating",
            ["Needs Improvement", "Meets Expectations", "Exceeds Expectations", "Outstanding"],
        )
        comments = st.text_area("Comments")
        submitted = st.form_submit_button("Save review", type="primary")
    if submitted:
        try:
            review = Review(
                employee_id=employee_options[employee_choice]["employee_id"],
                reviewer_id=employee_options[reviewer_choice]["employee_id"],
                review_date=review_date,
                performance_score=Decimal(str(score)),
                performance_rating=rating,
                comments=comments.strip() or None,
            )
            review_id = reviews.create_review(review)
            try:
                refresh_review_fact()
                st.success(f"Review saved (ID: {review_id}) and loaded into the warehouse.")
            except Exception as sync_exc:
                st.warning(f"Review saved (ID: {review_id}), but fact-table refresh failed: {sync_exc}")
        except Exception as exc:
            show_error(exc)

with tab_view:
    employee_filter = st.selectbox("Filter employee", ["All employees"] + list(employee_options.keys()))
    if st.button("Load reviews"):
        try:
            employee_id = None if employee_filter == "All employees" else employee_options[employee_filter]["employee_id"]
            rows = reviews.list_reviews(employee_id=employee_id, limit=500)
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        except Exception as exc:
            show_error(exc)
