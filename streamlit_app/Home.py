import os
import sys
from pathlib import Path
import tempfile

import streamlit as st
from dotenv import load_dotenv

# Ensure the project root (the folder containing app/) is importable.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

# Load Streamlit Cloud Secrets into environment variables.
try:
    secrets = st.secrets

    for key in (
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_PASSWORD",
        "DB_NAME",
        "DB_CONNECT_TIMEOUT",
    ):
        if key in secrets:
            os.environ[key] = str(secrets[key])

    # Streamlit Cloud stores the CA certificate as PEM text.
    ssl_ca_content = secrets.get("DB_SSL_CA")
    if ssl_ca_content:
        ca_path = Path(tempfile.gettempdir()) / "aiven_ca.pem"
        ca_path.write_text(str(ssl_ca_content).strip() + "\n")
        os.environ["DB_SSL_CA"] = str(ca_path)

except Exception:
    # Local development continues using the .env file.
    pass

st.set_page_config(
    page_title="Employee Analytics | Home",
    page_icon="📊",
    layout="wide",
)

st.title("Employee Analytics Platform")
st.write(
    "A centralized interface for employee onboarding, project allocation, "
    "performance reviews, and executive analytics."
)

st.subheader("Phase 4 modules")
c1, c2 = st.columns(2)
with c1:
    st.markdown("### HR Data Management")
    st.write("- Employee onboarding and updates")
    st.write("- Project creation and employee assignments")
    st.write("- Performance review entry")
with c2:
    st.markdown("### Executive Analytics")
    st.write("- Yearly performance trends")
    st.write("- Top employees by department")
    st.write("- Attrition and project allocation summaries")

st.info("Use the pages in the left sidebar to open each module.")

with st.expander("Database configuration"):
    st.write("The app reads the following environment variables from the project-root .env file:")
    st.code(
        "DB_HOST=localhost\n"
        "DB_PORT=3306\n"
        "DB_USER=root\n"
        "DB_PASSWORD=your_mysql_password\n"
        "DB_NAME=employee_oltp\n"
        "DB_CONNECT_TIMEOUT=10"
    )
    st.caption(
        "The OLTP database must be employee_oltp. Analytics queries also read "
        "employee_dw and employee_staging using fully qualified table names."
    )
