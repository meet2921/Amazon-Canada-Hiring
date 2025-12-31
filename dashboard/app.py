import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import subprocess
import sys
import json
import base64
import psycopg2

DB_CONFIG = {
    "dbname": "amazon_hiring_db",
    "user": "postgres",
    "password": "2004",
    "host": "localhost",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# -------------------------------------------------
# Page Config
# -------------------------------------------------
st.set_page_config(
    page_title="Amazon Canada Hiring Automation",
    layout="wide"
)

st.markdown(
    """
    <style>
    /* Remove Streamlit top header spacing completely */
    header[data-testid="stHeader"] {
        height: 0px !important;
        padding: 0 !important;
        margin: 0 !important;
        visibility: hidden;
    }

    /* Remove top padding of main container */
    section.main {
        padding-top: 0 !important;
    }

    /* Remove block container padding */
    section.main > div.block-container {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)
 

# -------------------------------------------------
# Header Renderer
# -------------------------------------------------
def image_to_base64(path):
    with open(path, "rb") as img:
        return base64.b64encode(img.read()).decode()

logo_base64 = image_to_base64(
    "D:/WORK/Amazon/Amazon-Canada-Hiring/dashboard/assets/tierce_india.png"
)


def render_header():
    col1, col2, col3 = st.columns([1, 3, 1], gap="small")

    with col1:
        st.markdown(
            f"""
            <div class="fade-in" style="
                text-align: left;
                padding-top: 4px;
            ">
                <img
                    src="data:image/png;base64,{logo_base64}"
                    width="110"
                    style="vertical-align: top;"
                >
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        st.markdown(
            """
            <div class="fade-in" style="text-align:center;">
                <h2 style="
                    margin: 0;
                    padding: 0;
                    line-height: 1.2;
                ">
                    Amazon Job Automation Dashboard
                </h2>
                <p style="
                    margin: 4px 0 0 0;
                    color: gray;
                    font-size: 14px;
                ">
                    Built by <b>Tierce India Pvt Ltd</b> | Client: <b>Amazon</b>
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col3:
        st.markdown(
            """
            <div class="fade-in" style="
                text-align: right;
                margin-top: 0;
                padding-top: 4px;
            ">
                <img
                    src="https://upload.wikimedia.org/wikipedia/commons/a/a9/Amazon_logo.svg"
                    width="110"
                    style="vertical-align: top;"
                >
            </div>
            """,
            unsafe_allow_html=True
        )


    # st.markdown(
    #     """
    #     <div style="
    #         height:2px;
    #         background: linear-gradient(to right, #ff9900, #facc15);
    #         margin-bottom:20px;">
    #     </div>
    #     """,
    #     unsafe_allow_html=True
    # )


# -------------------------------------------------
# Fade-in Animation
# -------------------------------------------------
st.markdown(
    """
    <style>
    /* Fade-in animation */
    @keyframes fadeIn {
        from {
            opacity: 0;
            transform: translateY(6px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .fade-in {
        animation: fadeIn 0.6s ease-in-out;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <style>
    /* Sticky footer */
    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: white;
        border-top: 1px solid #e5e7eb;
        text-align: center;
        font-size: 13px;
        color: #6b7280;
        padding: 8px 0;
        z-index: 100;
    }

    /* Prevent content overlap */
    .block-container {
        padding-bottom: 60px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <style>
    /* ============================= */
    /* Style ONLY Streamlit Tabs */
    /* ============================= */
    div[data-testid="stTabs"] button[role="tab"] {
        margin-right: 0px;        /* spacing between tabs */
        padding: 27px 79.6px;       /* inner padding */
        border-radius: 0px;
    }

    /* Hover effect */
    div[data-testid="stTabs"] button[role="tab"]:hover {
        background-color: rgba(255, 153, 0, 0.15);
    }

    /* Active tab */
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        border-bottom: 3px solid #ff9900;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# -------------------------------------------------
# Mobile Responsiveness
st.markdown(
    """
    <style>
    /* ===================================== */
    /* MOBILE RESPONSIVENESS */
    /* ===================================== */
    @media (max-width: 768px) {

        /* Header text */
        h2 {
            font-size: 20px !important;
        }

        /* Header logos */
        img {
            max-width: 80px !important;
            height: auto;
        }

        /* Header columns stack better */
        div[data-testid="column"] {
            justify-content: center;
        }

        /* Tabs container: horizontal scroll */
        div[data-testid="stTabs"] {
            overflow-x: auto;
            white-space: nowrap;
        }

        /* Tabs buttons: compact on mobile */
        div[data-testid="stTabs"] button[role="tab"] {
            padding: 12px 18px !important;
            font-size: 14px;
            margin-right: 6px;
        }

        /* Prevent content squeezing */
        section.main > div.block-container {
            padding-left: 10px;
            padding-right: 10px;
        }

        /* Dataframes: horizontal scroll */
        div[data-testid="stDataFrame"] {
            overflow-x: auto;
        }

        /* Footer text smaller */
        .footer {
            font-size: 11px;
            padding: 6px 0;
        }
    }
    </style>
    """,
    unsafe_allow_html=True
)



render_header()

tabs = st.tabs([
    "🏠 Overview",
    "🧾 Jobs Monitor",
    "📄 Resume Intelligence",
    "🎯 Matching Insights",
    "📧 Alerts"
])




# -------------------------------------------------
# DB Paths
# -------------------------------------------------

# -------------------------------------------------
# Script Paths
# -------------------------------------------------
SCRAPER_SCRIPT = "D:\\WORK\\Amazon\\Amazon-Canada-Hiring\\dashboard\\run_scrapper.py"
MATCHER_SCRIPT = "D:\\WORK\\Amazon\\Amazon-Canada-Hiring\\automation\\hourly_matcher.py"
PYTHON_EXECUTABLE = sys.executable

# -------------------------------------------------
# Keywords
# -------------------------------------------------
SKILL_KEYWORDS = [
    "python", "sql", "tensorflow", "pandas", "numpy", "scikit-learn",
    "matplotlib", "seaborn", "machine learning", "data science",
    "deep learning", "time series", "svm", "random forest",
    "logistic regression", "decision tree", "data analysis",
    "feature engineering", "model training", "eda", "visualization", "statistics"
]

QUALIFICATION_KEYWORDS = {
    "Bachelor Completed": [
        "bachelor", "undergraduate", "b.tech", "b.e", "bca", "bs"
    ],
    "Master Completed": [
        "master", "postgraduate", "m.tech", "m.e", "msc", "mba", "ms"
    ],
    "Internship": [
        "intern", "internship", "student program"
    ],
    "Experience Required": [
        "experience", "years", "yrs", "professional experience"
    ]
}


# -------------------------------------------------
# Helpers
# -------------------------------------------------
@st.cache_data
def load_static_df(query):
    conn = get_connection()
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def load_live_df(query):
    conn = get_connection()
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def extract_skills_from_text(text: str):
    text = text.lower()
    found = []

    for skill in SKILL_KEYWORDS:
        if skill in text:
            found.append(skill)

    return ", ".join(sorted(set(found)))

def classify_qualification(text: str):
    if not isinstance(text, str):
        return "Any"

    text = text.lower()

    matched = []

    for category, keywords in QUALIFICATION_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                matched.append(category)
                break

    # Priority logic
    if "Internship" in matched:
        return "Internship"
    if "Master Completed" in matched:
        return "Master Completed"
    if "Bachelor Completed" in matched:
        return "Bachelor Completed"
    if "Experience Required" in matched:
        return "Experience Required"

    return "Any"


# -------------------------------------------------
# Attractive Log Renderer
# -------------------------------------------------
def render_match_logs(logs):
    st.markdown("""
    <style>
    .log-card {
        background: linear-gradient(135deg, #f0fff4, #e6fffa);
        border-left: 6px solid #22c55e;
        padding: 16px 20px;
        border-radius: 12px;
        margin-bottom: 14px;
        box-shadow: 0 6px 14px rgba(0,0,0,0.08);
        transition: transform 0.2s ease;
    }
    .log-card:hover {
        transform: scale(1.02);
    }
    .email {
        font-weight: 600;
        font-size: 16px;
        color: #065f46;
    }
    .meta {
        margin-top: 6px;
        font-size: 14px;
        color: #064e3b;
    }
    .badge {
        display: inline-block;
        background: #22c55e;
        color: white;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 12px;
        margin-left: 8px;
    }
    </style>
    """, unsafe_allow_html=True)

    for log in logs:
        st.markdown(f"""
        <div class="log-card">
            <div class="email">✅ {log['email']}</div>
            <div class="meta">
                📊 <b>{log['jobs']}</b> jobs matched
                <span class="badge">Threshold {log['threshold']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


# =================================================
# 🏠 OVERVIEW
# =================================================
with tabs[0]:

    st.title("🚀 Amazon Canada Hiring Automation")

    jobs = load_live_df("SELECT * FROM amazon_jobs")
    resumes = load_live_df("SELECT * FROM resumes")
    alerts = load_live_df("SELECT * FROM alerts")


    col1, col2, col3 = st.columns(3)
    col1.metric("Total Jobs", len(jobs))
    col2.metric("Total Resumes", len(resumes))
    col3.metric("Alerts Sent", len(alerts))

    st.subheader("🕒 System Status")
    st.write("Last Job Scraped:", jobs["scraped_at"].max())
    st.write("Last Alert Sent:", alerts["sent_at"].max())

    # ---------- SMART KPIs ----------
    today = datetime.today().date()

    alerts_today = alerts[
        pd.to_datetime(alerts["sent_at"]).dt.date == today
    ]

    avg_matches_per_resume = (
        alerts.groupby("user_email").size().mean()
        if not alerts.empty else 0
    )

    new_jobs_7d = jobs[
        pd.to_datetime(jobs["posted_date"]).dt.date >= today - pd.Timedelta(days=7)
    ]

    st.subheader("📊 Key Performance Indicators")

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    kpi1.metric("📨 Alerts Today", len(alerts_today))
    kpi2.metric("📊 Avg Matches / Resume", round(avg_matches_per_resume, 1))
    kpi3.metric("🆕 Jobs (Last 7 Days)", len(new_jobs_7d))
    kpi4.metric("⚡ System Accuracy", "High")

# =================================================
# 🧾 JOBS MONITOR
# =================================================
with tabs[1]:

    st.title("🧾 Job Monitoring")

    jobs = load_live_df(
        """
        SELECT job_id, title, location, posted_date, job_url, basic_qualifications
        FROM amazon_jobs
        ORDER BY posted_date DESC
        """
    )


    # -----------------------------
    # Convert posted_date
    # -----------------------------
    jobs["posted_date"] = pd.to_datetime(jobs["posted_date"]).dt.date

    # -----------------------------
    # Add Qualification Column
    # -----------------------------
    jobs["qualification_type"] = jobs["basic_qualifications"].apply(classify_qualification)

    # -----------------------------
    # Filters Row
    # -----------------------------
    col1, col2, col3 = st.columns(3)

    # Location Filter
    with col1:
        location = st.selectbox(
            "📍 Location",
            ["All"] + sorted(jobs["location"].dropna().unique().tolist())
        )

    # Posted Date Filter
    with col2:
        date_filter = st.selectbox(
            "📅 Posted Date",
            ["All", "Last 1 Day", "Last 7 Days", "Last 30 Days", "Custom Range"]
        )

    # Qualification Filter
    with col3:
        qualification_filter = st.selectbox(
            "🎓 Basic Qualification",
            ["Any"] + list(QUALIFICATION_KEYWORDS.keys())
        )


    # -----------------------------
    # Apply Location Filter
    # -----------------------------
    if location != "All":
        jobs = jobs[jobs["location"] == location]

    # -----------------------------
    # Apply Date Filter
    # -----------------------------
    today = datetime.today().date()

    if date_filter == "Last 1 Day":
        jobs = jobs[jobs["posted_date"] >= today - pd.Timedelta(days=1)]

    elif date_filter == "Last 7 Days":
        jobs = jobs[jobs["posted_date"] >= today - pd.Timedelta(days=7)]

    elif date_filter == "Last 30 Days":
        jobs = jobs[jobs["posted_date"] >= today - pd.Timedelta(days=30)]

    elif date_filter == "Custom Range":
        start_date, end_date = st.date_input(
            "Select Date Range",
            value=(today - pd.Timedelta(days=7), today)
        )

        if start_date and end_date:
            jobs = jobs[
                (jobs["posted_date"] >= start_date) &
                (jobs["posted_date"] <= end_date)
            ]

    # -----------------------------
    # Apply Qualification Filter
    # -----------------------------
    if qualification_filter != "Any":       
        jobs = jobs[jobs["qualification_type"] == qualification_filter]


    # -----------------------------
    # Display Table
    # -----------------------------
    st.dataframe(
        jobs,
        use_container_width=True,
        column_config={
            "job_url": st.column_config.LinkColumn("Apply")
        }
    )



# =================================================
# 📄 RESUMES
# =================================================
with tabs[2]:

    st.title("📄 Resume Intelligence")

    resumes = load_live_df(
        """
        SELECT user_email, resume_text, uploaded_at
        FROM resumes
        ORDER BY uploaded_at DESC
        """
    )

    resumes["skills"] = resumes["resume_text"].apply(extract_skills_from_text)

    resumes = resumes[["user_email", "skills", "uploaded_at"]]

    st.dataframe(
        resumes,
        use_container_width=True,
        column_config={
            "skills": st.column_config.TextColumn(
                "Extracted Skills",
                width="large"
            )
        }
    )

# =================================================
# 🎯 MATCHING INSIGHTS
# =================================================
with tabs[3]:

    st.title("🎯 Matching Insights")

    matches = load_live_df(
        """
        SELECT user_email, job_id, match_score, sent_at
        FROM alerts
        """
    )

    unique_resumes_matched = matches["user_email"].nunique()
    total_resumes = resumes["user_email"].nunique()
    
    match_success_rate = (
        (unique_resumes_matched / total_resumes) * 100
        if total_resumes else 0
    )

    high_quality_matches = matches[matches["match_score"] >= 40]

    hq_rate = (
        (len(high_quality_matches) / len(matches)) * 100
        if not matches.empty else 0
    )

    st.metric(
        "⭐ High-Quality Match Rate",
        f"{hq_rate:.1f}%",
        help="Matches with score ≥ 40%"
    )

    st.metric(
        "🎯 Resume Match Success Rate",
        f"{match_success_rate:.1f}%",
        help="Percentage of uploaded resumes that received at least one job match"
    )

    # =================================================
    # 📊 AMAZON-STYLE HIRING FUNNEL
    # =================================================
    st.subheader("📊 Amazon-Style Hiring Funnel")

    # Funnel counts
    total_resumes = resumes["user_email"].nunique()
    total_jobs = jobs["job_id"].nunique()
    total_matches = len(matches)
    high_quality_matches = matches[matches["match_score"] >= 40]
    alerts = matches[["user_email", "job_id"]].drop_duplicates().shape[0]

    # Funnel DataFrame
    funnel_df = pd.DataFrame({
        "Stage": [
            "📄 Resumes Uploaded",
            "🔍 Jobs Evaluated",
            "🎯 Matches Found",
            "⭐ High-Quality Matches",
            "📧 Alerts Sent"
        ],
        "Count": [
            total_resumes,
            total_jobs,
            total_matches,
            len(high_quality_matches),
            alerts
        ]
    })

    # Display Funnel Table
    st.dataframe(
        funnel_df,
        use_container_width=True
    )

    st.subheader("📉 Funnel Drop-Off Visualization")

    st.bar_chart(
        funnel_df.set_index("Stage")["Count"]
    )


    if matches.empty:
        st.info("No matching alerts generated yet.")
        st.stop()

    st.subheader("📈 Match Score Distribution")
    st.bar_chart(matches["match_score"])

    st.subheader("🗓 Matches Over Time")
    matches["date"] = pd.to_datetime(matches["sent_at"]).dt.date
    daily = matches.groupby("date").size()
    st.line_chart(daily)

    st.subheader("📐 Funnel Conversion Rates")

    def safe_rate(a, b):
        return (a / b * 100) if b else 0

    conversion_df = pd.DataFrame({
        "Conversion": [
            "Resume → Match",
            "Match → High-Quality",
            "High-Quality → Alert"
        ],
        "Rate (%)": [
            round(safe_rate(total_matches, total_resumes), 1),
            round(safe_rate(len(high_quality_matches), total_matches), 1),
            round(safe_rate(alerts, len(high_quality_matches)), 1)
        ]
    })

    st.dataframe(
        conversion_df,
        use_container_width=True
    )


    st.subheader("🔥 Top Skills Driving Matches")

    skill_frequency = {}

    for skill in SKILL_KEYWORDS:
        skill_frequency[skill] = matches[
            matches["job_id"].notna()
        ].shape[0]

    skill_df = (
        pd.DataFrame(skill_frequency.items(), columns=["Skill", "Matches"])
        .sort_values("Matches", ascending=False)
        .head(8)
    )

    st.bar_chart(skill_df.set_index("Skill"))


    # --------- Beautiful Logs ---------
    st.subheader("🧾 Recent Matching Activity")

    summary = (
        matches.groupby("user_email")
        .agg(
            jobs=("job_id", "count"),
            threshold=("match_score", "mean")
        )
        .reset_index()
        .sort_values("jobs", ascending=False)
        .head(7)
    )

    logs = [
        {
            "email": row["user_email"],
            "jobs": int(row["jobs"]),
            "threshold": round(row["threshold"], 1)
        }
        for _, row in summary.iterrows()
    ]

    render_match_logs(logs)

    st.subheader("👤 Most Active Candidates")

    top_candidates = (
        matches.groupby("user_email")
        .size()
        .sort_values(ascending=False)
        .head(5)
    )

    st.dataframe(
        top_candidates.reset_index(name="Matched Jobs"),
        use_container_width=True
    )


# =================================================
# 📧 ALERTS
# =================================================
with tabs[4]:

    st.title("📧 Alert History")

    alerts = load_live_df(
        """
        SELECT user_email, job_id, match_score, sent_at
        FROM alerts
        ORDER BY sent_at DESC
        """
    )


    st.dataframe(alerts, use_container_width=True)




def render_footer():
    st.markdown(
        """
        <div class="footer">
            © 2025 <b>Tierce India Pvt Ltd</b> ·
            Amazon Job Automation System ·
            All Rights Reserved
        </div>
        """,
        unsafe_allow_html=True
    )


   
render_footer()
