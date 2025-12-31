import re
import numpy as np
import time
from pathlib import Path
import psycopg2

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

# ===============================
# DATABASE CONFIG
# ===============================

DB_CONFIG = {
    "dbname": "amazon_hiring_db",
    "user": "postgres",
    "password": "2004",
    "host": "localhost",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# ===============================
# LOAD SBERT ONCE
# ===============================

sbert_model = SentenceTransformer("all-MiniLM-L6-v2")

# ===============================
# SKILL VOCABULARY
# ===============================

SKILL_LIST = {
    "python", "sql", "aws", "spark", "etl", "pipelines",
    "machine learning", "ml", "ai", "nlp", "llm", "rag",
    "tensorflow", "pytorch", "xgboost", "pandas",
    "sagemaker", "lambda", "docker", "kubernetes"
}

# ===============================
# HELPERS
# ===============================

def clean(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_skills(text: str):
    text = clean(text)
    return {s for s in SKILL_LIST if s in text}


def confidence_label(score):
    if score >= 50:
        return "High Match"
    if score >= 30:
        return "Medium Match"
    return "Low Match"


def auto_threshold(scores):
    if not scores:
        return 20
    return max(
        np.percentile(scores, 80),
        np.mean(scores) + np.std(scores),
        20
    )


def to_python_types(obj):
    import numpy as np
    if isinstance(obj, dict):
        return {k: to_python_types(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_python_types(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    return obj

# ===============================
# LOAD JOBS (PostgreSQL)
# ===============================

def load_jobs():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT job_id,
               title,
               location,
               description,
               basic_qualifications,
               preferred_qualifications,
               job_url,
               posted_date
        FROM amazon_jobs
        WHERE processed = FALSE
    """)

    rows = cur.fetchall()
    cur.close()
    conn.close()

    jobs = []
    for r in rows:
        jobs.append({
            "job_id": r[0],
            "title": r[1],
            "location": r[2],
            "description": r[3] or "",
            "basic_qualifications": r[4] or "",
            "preferred_qualifications": r[5] or "",
            "url": r[6],
            "posted_date": r[7],
        })

    return jobs


def build_job_text(job):
    return clean(
        f"{job['description']} "
        f"{job['basic_qualifications']} "
        f"{job['preferred_qualifications']}"
    )

# ===============================
# MAIN MATCHING FUNCTION
# ===============================

def run_matching(resume_text: str, email: str):
    start = time.time()
    MAX_TIME = 90

    def check_timeout():
        if time.time() - start > MAX_TIME:
            raise TimeoutError("Matching timeout")

    resume_text = clean(resume_text)
    if len(resume_text) < 200:
        return []

    resume_skills = extract_skills(resume_text)

    jobs = load_jobs()
    if not jobs:
        return []

    job_texts = [build_job_text(j) for j in jobs]

    # ---------- TF-IDF ----------
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=5000
    )

    tfidf = vectorizer.fit_transform([resume_text] + job_texts)
    tfidf_scores = cosine_similarity(tfidf[0:1], tfidf[1:])[0] * 100

    check_timeout()

    # ---------- SBERT ----------
    resume_emb = sbert_model.encode(
        resume_text,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    job_embs = sbert_model.encode(
        job_texts,
        convert_to_numpy=True,
        batch_size=16,
        show_progress_bar=False
    )

    semantic_scores = cosine_similarity(
        resume_emb.reshape(1, -1),
        job_embs
    )[0] * 100

    check_timeout()

    # ---------- FINAL SCORE ----------
    matches = []

    for i, job in enumerate(jobs):
        jd_skills = extract_skills(
            job["basic_qualifications"] + " " +
            job["preferred_qualifications"]
        )

        if jd_skills:
            coverage = len(resume_skills & jd_skills) / len(jd_skills) * 100
            missing_penalty = len(jd_skills - resume_skills) * 3
        else:
            coverage = 50
            missing_penalty = 0

        final_score = (
            0.4 * semantic_scores[i] +
            0.25 * tfidf_scores[i] +
            0.25 * coverage
        ) - missing_penalty

        final_score = round(max(final_score, 0), 2)

        matches.append({
            **job,
            "match_score": final_score,
            "confidence": confidence_label(final_score),
            "skill_coverage": round(coverage, 2),
            "semantic_score": round(semantic_scores[i], 2),
            "tfidf_score": round(tfidf_scores[i], 2)
        })

    # ---------- AUTO THRESHOLD ----------
    scores = [m["match_score"] for m in matches]
    threshold = auto_threshold(scores)

    filtered = [
        m for m in matches
        if m["match_score"] >= threshold
    ]

    filtered.sort(key=lambda x: x["match_score"], reverse=True)

    print(f"[MATCH] {email} → {len(filtered)} jobs matched (threshold={threshold:.1f})")

    return to_python_types(filtered)
