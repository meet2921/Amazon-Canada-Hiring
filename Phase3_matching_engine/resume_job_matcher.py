import os
import ssl
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH)

print("[ENV] SMTP_SERVER =", os.getenv("SMTP_SERVER"))
print("[ENV] SMTP_EMAIL =", os.getenv("SMTP_EMAIL"))


SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

def confidence_label(score):
    if score >= 50:
        return "High Match"
    elif score >= 30:
        return "Medium Match"
    return "Low Match"


def send_digest_email(to_email, name, jobs):
    msg = EmailMessage()
    msg["Subject"] = f"Amazon Job Matches Found ({len(jobs)} roles)"
    msg["From"] = SMTP_EMAIL
    msg["To"] = to_email

    body = f"""
Hi {name},

We found {len(jobs)} Amazon jobs that match your resume.

Here are the top matches:
"""

    for i, job in enumerate(jobs, start=1):
        body += f"""
{i}. {job['title']}
   Match Score: {job['match_score']:.1f}%
   Apply: {job['url']}
"""

    body += """

You will now receive alerts when NEW matching jobs are posted.

Best regards,
Amazon Hiring Automation
"""

    msg.set_content(body)

    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as server:
        server.starttls(context=context)
        server.login(SMTP_EMAIL, SMTP_PASSWORD)
        server.send_message(msg)


def send_email(to_email, name, job_title, score, job_url, posted_date):
    if not SMTP_SERVER or not SMTP_EMAIL or not SMTP_PASSWORD:
        raise RuntimeError("SMTP environment variables not loaded")

    msg = EmailMessage()
    msg["Subject"] = f"Amazon Job Match Found – {job_title}"
    msg["From"] = SMTP_EMAIL
    msg["To"] = to_email

    confidence = confidence_label(score)

    msg.set_content(f"""
Dear {name},

A new Amazon job has been identified as a match for your resume.

📌 Job Title: {job_title}
📍 Posted Date: {posted_date}
📊 Match Score: {score:.2f}

🔗 Apply here:
{job_url}

Best regards,
Amazon Hiring Automation
""")

    context = ssl.create_default_context()

    try:
        print(f"[SMTP] Connecting to {SMTP_SERVER}:{SMTP_PORT}")

        if SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(
                SMTP_SERVER,
                SMTP_PORT,
                context=context,
                timeout=30
            )
        else:
            server = smtplib.SMTP(
                SMTP_SERVER,
                SMTP_PORT,
                timeout=30
            )
            server.connect(SMTP_SERVER, SMTP_PORT)
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()

        server.login(SMTP_EMAIL, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()

        print("[SMTP] Email sent successfully")

    except Exception as e:
        print("❌ SMTP ERROR")
        print("SERVER:", SMTP_SERVER)
        print("PORT:", SMTP_PORT)
        print("EMAIL:", SMTP_EMAIL)
        raise e
