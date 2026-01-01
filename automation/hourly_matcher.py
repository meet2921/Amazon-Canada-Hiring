import sys
import time
from pathlib import Path
import psycopg2

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from final_pipeline import run_matching
from Phase3_matching_engine.resume_job_matcher import send_email

# =====================================================
# DATABASE CONFIG
# =====================================================

DB_CONFIG = {
    "dbname": "amazon_hiring_db",
    "user": "postgres",
    "password": "2004",
    "host": "localhost",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# =====================================================
# HELPERS
# =====================================================

def job_is_new(job):
    """
    Future hook: restrict alerts to newly posted jobs.
    Currently always true.
    """
    return True

# =====================================================
# DATA ACCESS
# =====================================================

def get_all_resumes(cur):
    cur.execute("""
        SELECT user_email, resume_text
        FROM resumes
    """)
    return cur.fetchall()


def alert_already_sent(cur, email, job_id):
    cur.execute(
        """
        SELECT 1
        FROM alerts
        WHERE user_email = %s
          AND job_id = %s
        """,
        (email, job_id)
    )
    return cur.fetchone() is not None


def save_alert(cur, email, job_id, score):
    cur.execute(
        """
        INSERT INTO alerts (user_email, job_id, match_score)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_email, job_id) DO NOTHING
        """,
        (email, job_id, score)
    )


def mark_job_processed(cur, job_id):
    cur.execute(
        """
        UPDATE amazon_jobs
        SET processed = TRUE
        WHERE job_id = %s
        """,
        (job_id,)
    )

# =====================================================
# MAIN MATCHER
# =====================================================

def hourly_match():
    conn = get_connection()
    cur = conn.cursor()

    try:
        resumes = get_all_resumes(cur)

        for email, resume_text in resumes:
            matches = run_matching(resume_text, email)

            for job in matches:
                job_id = job["job_id"]

                # 🔒 GLOBAL JOB DEDUPE
                cur.execute(
                    "SELECT processed FROM amazon_jobs WHERE job_id = %s",
                    (job_id,)
                )
                row = cur.fetchone()

                if row and row[0] is True:
                    continue

                # 🔒 PER-USER DEDUPE
                if alert_already_sent(cur, email, job_id):
                    continue

                if not job_is_new(job):
                    continue

                try:
                    send_email(
                        email,
                        email.split("@")[0],
                        job["title"],
                        job["match_score"],
                        job["url"],
                        job.get("posted_date", "Not specified")
                    )

                    save_alert(
                        cur,
                        email,
                        job_id,
                        job["match_score"]
                    )

                    save_alert(cur, email, job_id, job["match_score"])
                    # Mark globally processed ONLY ONCE
                    mark_job_processed(cur, job_id)
                    conn.commit()

                    time.sleep(8)

                except Exception as e:
                    conn.rollback()
                    print("❌ Email failed:", e)

    finally:
        cur.close()
        conn.close()

# =====================================================
# ENTRY POINT
# =====================================================

if __name__ == "__main__":
    hourly_match()
