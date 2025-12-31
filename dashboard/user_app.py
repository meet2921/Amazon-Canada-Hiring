import streamlit as st
import requests
import time
import pandas as pd
from textwrap import dedent
import streamlit.components.v1 as components


# =================================================
# CONFIG
# =================================================
API_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Amazon Job Match – Candidate Portal",
    layout="wide"
)

# =================================================
# HELPERS
# =================================================
HIGH_MATCH_THRESHOLD = 50
MEDIUM_MATCH_THRESHOLD = 30

def badge_class_from_score(score: float) -> str:
    if score >= HIGH_MATCH_THRESHOLD:
        return "high"
    elif score >= MEDIUM_MATCH_THRESHOLD:
        return "medium"
    return "low"

def confidence_label(score: float) -> str:
    if score >= HIGH_MATCH_THRESHOLD:
        return "High Match"
    elif score >= MEDIUM_MATCH_THRESHOLD:
        return "Medium Match"
    return "Low Match"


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

# =================================================
# AMAZON-STYLE UI
# =================================================
st.markdown("""
<style>
html, body {
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
}

/* ---------- Header ---------- */
.hero-title {
    font-size: 36px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    font-weight: 700;
}
.hero-subtitle {
    color: #6b7280;
    font-size: 16px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    margin-top: 4px;
}

/* ---------- KPI Cards ---------- */
.kpi {
    background: white;
    border-radius: 14px;
    padding: 18px;
    border: 1px solid #e5e7eb;
    text-align: center;
}
.kpi h3 {
    font-size: 28px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    margin: 0;
}
.kpi p {
    margin-top: 6px;
    color: #6b7280;
    font-size: 14px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
}

/* ---------- Badges ---------- */
.badge {
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    font-weight: 600;
}
.low { background: #fee2e2; color: #991b1b; }
.medium { background: #fef3c7; color: #92400e; }
.high { background: #dcfce7; color: #166534; }


</style>
""", unsafe_allow_html=True)

# =================================================
# SESSION STATE
# =================================================
if "job_id" not in st.session_state:
    st.session_state.job_id = None

# =================================================
# HEADER
# =================================================
st.markdown("""
<div>
    <div class="hero-title">Amazon Job Matching Portal</div>
    <div class="hero-subtitle">
        Upload your resume and discover how it aligns with Amazon job opportunities
    </div>
</div>
""", unsafe_allow_html=True)

st.divider()

render_footer()

# =================================================
# STEP 1 – UPLOAD
# =================================================
if st.session_state.job_id is None:

    st.subheader("📄 Upload Your Resume")

    email = st.text_input("Email address", placeholder="you@example.com")
    resume_file = st.file_uploader("Upload PDF resume", type=["pdf"])

    if st.button("Upload & Start Matching"):
        if not email or not resume_file:
            st.warning("Please provide email and resume.")
            st.stop()

        with st.spinner("Uploading and parsing resume..."):
            resp = requests.post(
                f"{API_BASE_URL}/upload-resume",
                files={"file": resume_file},
                data={"email": email}
            )

        if resp.status_code != 200 or resp.json().get("status") != "started":
            st.error("Resume upload or parsing failed.")
            st.stop()

        st.session_state.job_id = resp.json()["job_id"]
        st.success("Resume uploaded successfully!")
        st.rerun()

    st.stop()

# =================================================
# STEP 2 – SAFE STATUS POLLING
# =================================================
st.subheader("⏳ Processing Status")
status_placeholder = st.empty()

for _ in range(60):  # max ~2 minutes
    status_resp = requests.get(
        f"{API_BASE_URL}/status/{st.session_state.job_id}"
    ).json()

    status = status_resp.get("status", "unknown")
    status_placeholder.info(f"Pipeline Status: **{status.upper()}**")

    if status in ("completed", "failed"):
        break

    time.sleep(2)

if status == "failed":
    st.error(status_resp.get("error", "Pipeline failed"))
    st.stop()

st.success("Matching completed!")
st.divider()

# =================================================
# STEP 3 – RESULTS
# =================================================
results = requests.get(
    f"{API_BASE_URL}/results/{st.session_state.job_id}"
).json()

jobs = results.get("matched_jobs", [])
if not jobs:
    st.warning("No matching jobs found.")
    st.stop()

df = pd.DataFrame(jobs)

# =================================================
# KPI SUMMARY
# =================================================
st.subheader("📊 Your Match Summary")

avg_score = df["match_score"].mean()
max_score = df["match_score"].max()
high_conf = (df["confidence"] != "Low Match").sum()

c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"<div class='kpi'><h3>{len(df)}</h3><p>Jobs Matched</p></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='kpi'><h3>{high_conf}</h3><p>High Confidence</p></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='kpi'><h3>{avg_score:.1f}%</h3><p>Average Match</p></div>", unsafe_allow_html=True)
c4.markdown(f"<div class='kpi'><h3>{max_score:.1f}%</h3><p>Best Match</p></div>", unsafe_allow_html=True)

# =================================================
# HIRING FUNNEL
# =================================================
st.subheader("🧭 Hiring Pipeline")

funnel_df = pd.DataFrame({
    "Stage": [
        "Resume Uploaded",
        "Jobs Evaluated",
        "Semantic Score ≥ 40",
        "Final Matches"
    ],
    "Count": [
        1,
        len(df),
        (df["semantic_score"] >= 40).sum(),
        high_conf
    ]
})

st.bar_chart(funnel_df.set_index("Stage"))

# =================================================
# JOB CARDS (2-COLUMN)
# =================================================
st.subheader("📋 Matched Amazon Jobs")

cards_html = """
<style>
.grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 18px;
}
.job-card {
    border: 1px solid #e5e7eb;
    border-radius: 16px;
    padding: 20px;
    background: white;
}
.job-title {
    font-size: 18px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    font-weight: 600;
}
.job-location {
    color: #6b7280;
    font-size: 14px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    margin-top: 4px;
}
.badge {
    padding: 4px 12px;
    border-radius: 999px;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    font-size: 12px;
    font-weight: 600;
}
.low { background: #fee2e2; color: #991b1b; }
.medium { background: #fef3c7; color: #92400e; }
.high { background: #dcfce7; color: #166534; }
.apply-btn a {
    display: inline-block;
    margin-top: 14px;
    background: #ff9900;
    color: black;
    padding: 8px 16px;
    border-radius: 8px;
    font-weight: 600;
    font-family: "Amazon Ember", "Segoe UI", sans-serif;
    text-decoration: none;
}
</style>

<div class="grid">
"""

for _, row in df.iterrows():
    score = row["match_score"]
    cards_html += f"""
    <div class="job-card">
        <div class="job-title">{row['title']}</div>
        <div class="job-location">{row['location']}</div>

        <div style="margin-top:10px; font-family: "Amazon Ember", "Segoe UI", sans-serif;">
            <span class="badge {badge_class_from_score(score)}">
                {confidence_label(score)}
            </span>
            &nbsp; <b>{score:.1f}% match</b>
        </div>

        <div style="margin-top:8px; font-size:14px; font-family: "Amazon Ember", "Segoe UI", sans-serif;">·
            Semantic Score: {row['semantic_score']:.1f}
        </div>

        <div class="apply-btn">
            <a href="{row['url']}" target="_blank">
                Apply on Amazon.jobs
            </a>
        </div>
    </div>
    """

cards_html += "</div>"

components.html(cards_html, height=900, scrolling=True)



render_footer()

render_footer()
import psycopg2
import smtplib
