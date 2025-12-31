import uuid
import threading
import psycopg2
from pathlib import Path
import traceback
import hashlib
import re
import unicodedata

PIPELINE_STATUS = {}
PIPELINE_RESULTS = {}

# =================================================
# DATABASE CONFIG
# =================================================

DB_CONFIG = {
    "dbname": "amazon_hiring_db",
    "user": "postgres",
    "password": "2004",
    "host": "localhost",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# =================================================
# CANONICAL RESUME FINGERPRINT (UNCHANGED)
# =================================================

def canonical_resume_fingerprint(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = sorted(set(text.split()))
    stable_text = " ".join(tokens)
    return hashlib.sha256(stable_text.encode("utf-8")).hexdigest()


def compute_hash(text: str) -> str:
    return canonical_resume_fingerprint(text)

# =================================================
# PIPELINE STORAGE
# =================================================

def get_matched_jobs(job_id: str):
    return PIPELINE_RESULTS.get(job_id, [])

# =================================================
# DB HELPERS (PostgreSQL)
# =================================================

def save_alert(cur, email, job_id, score):
    cur.execute("""
        INSERT INTO alerts (user_email, job_id, match_score)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_email, job_id) DO NOTHING
    """, (email, job_id, score))


def clear_user_alerts(cur, email):
    cur.execute(
        "DELETE FROM alerts WHERE user_email = %s",
        (email,)
    )


def resume_already_processed(email: str, resume_text: str) -> bool:
    resume_hash = compute_hash(resume_text)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT resume_hash FROM resumes WHERE user_email = %s",
        (email,)
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        return False

    return row[0] == resume_hash


def save_resume(cur, email, text):
    resume_hash = compute_hash(text)

    cur.execute("""
        INSERT INTO resumes (user_email, resume_text, resume_hash)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_email)
        DO UPDATE SET
            resume_text = EXCLUDED.resume_text,
            resume_hash = EXCLUDED.resume_hash,
            updated_at = CURRENT_TIMESTAMP
    """, (email, text, resume_hash))

# =================================================
# PIPELINE ENTRY
# =================================================

def start_pipeline_async(resume_text, email):
    if resume_already_processed(email, resume_text):
        print(f"[SKIP] Same resume uploaded again for {email}")
        return {
            "status": "skipped",
            "reason": "Resume already processed",
            "job_id": None
        }

    job_id = str(uuid.uuid4())

    PIPELINE_STATUS[job_id] = {
        "status": "started",
        "steps": {
            "parsing": "done",
            "saving": "pending",
            "matching": "pending",
            "email": "pending"
        },
        "error": None
    }

    threading.Thread(
        target=_worker,
        args=(job_id, resume_text, email),
        daemon=True
    ).start()

    return {
        "status": "started",
        "job_id": job_id
    }

# =================================================
# WORKER
# =================================================

def _worker(job_id, resume_text, email):
    try:
        from final_pipeline import run_matching
        from Phase3_matching_engine.resume_job_matcher import send_digest_email

        conn = get_connection()
        cur = conn.cursor()

        # ---------- SAVE ----------
        PIPELINE_STATUS[job_id]["status"] = "saving"
        PIPELINE_STATUS[job_id]["steps"]["saving"] = "running"

        cur.execute(
            "SELECT resume_hash FROM resumes WHERE user_email = %s",
            (email,)
        )
        row = cur.fetchone()

        old_hash = row[0] if row else None
        new_hash = compute_hash(resume_text)

        is_new_user = old_hash is None
        is_updated_resume = (old_hash is not None and old_hash != new_hash)

        save_resume(cur, email, resume_text)

        if is_updated_resume:
            clear_user_alerts(cur, email)

        conn.commit()
        PIPELINE_STATUS[job_id]["steps"]["saving"] = "done"

        # ---------- MATCH ----------
        PIPELINE_STATUS[job_id]["status"] = "matching"
        PIPELINE_STATUS[job_id]["steps"]["matching"] = "running"

        matches = run_matching(resume_text, email)
        PIPELINE_RESULTS[job_id] = matches

        PIPELINE_STATUS[job_id]["steps"]["matching"] = "done"

        # ---------- EMAIL (DIGEST) ----------
        PIPELINE_STATUS[job_id]["status"] = "email"
        PIPELINE_STATUS[job_id]["steps"]["email"] = "running"

        trigger_digest = is_new_user or is_updated_resume

        if trigger_digest and matches:
            try:
                send_digest_email(
                    to_email=email,
                    name=email.split("@")[0],
                    jobs=matches
                )

                for job in matches:
                    save_alert(
                        cur,
                        email,
                        job["job_id"],
                        job["match_score"]
                    )

                conn.commit()

            except Exception as e:
                conn.rollback()
                print("Digest email failed:", e)

        else:
            print(f"[INFO] No digest needed for {email}")

        PIPELINE_STATUS[job_id]["steps"]["email"] = "done"
        PIPELINE_STATUS[job_id]["status"] = "completed"

    except Exception as e:
        traceback.print_exc()
        PIPELINE_STATUS[job_id]["status"] = "failed"
        PIPELINE_STATUS[job_id]["error"] = str(e)

    finally:
        try:
            cur.close()
            conn.close()
        except Exception:
            pass
