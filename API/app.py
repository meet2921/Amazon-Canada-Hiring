from fastapi import FastAPI, UploadFile, File, Form
import tempfile, os

from phase2_resume_parser.resume_parser import parse_resume
from .service import (
    start_pipeline_async,
    PIPELINE_STATUS,
    PIPELINE_RESULTS,
)

app = FastAPI()

@app.post("/upload-resume")
async def upload_resume(
    email: str = Form(...),
    file: UploadFile = File(...)
):
    suffix = os.path.splitext(file.filename)[-1]

    # ---------- SAVE TEMP FILE ----------
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        resume_path = tmp.name

    try:
        # ---------- PARSE RESUME ----------
        parsed = parse_resume(resume_path)
        resume_text = parsed.get("full_text", "")

        # ---------- VALIDATE ----------
        if not resume_text or len(resume_text.strip()) < 50:
            return {
                "status": "failed",
                "reason": "Resume text too short or unreadable"
            }

        # ---------- START PIPELINE ----------
        result = start_pipeline_async(resume_text, email)

        if result.get("status") == "skipped":
            return {
                "status": "already_processed",
                "message": "Resume already uploaded. No new processing required."
            }

        # ---------- NORMAL FLOW ----------
        return {
            "status": "started",
            "job_id": result.get("job_id")
        }

    finally:
        # ---------- CLEANUP ----------
        try:
            os.unlink(resume_path)
        except Exception:
            pass


@app.get("/status/{job_id}")
def get_status(job_id: str):
    status = PIPELINE_STATUS.get(job_id)
    if not status:
        return {"error": "Invalid job_id"}

    # 🔒 Safety: replace any Ellipsis
    for k, v in status.get("steps", {}).items():
        if v is ...:
            status["steps"][k] = "unknown"

    if status.get("error") is ...:
        status["error"] = None

    return status


@app.get("/results/{job_id}")
def get_results(job_id: str):
    if job_id not in PIPELINE_STATUS:
        return {"error": "Invalid job_id"}

    status = PIPELINE_STATUS[job_id]["status"]

    if status == "started" or status == "matching" or status == "saving":
        return {
            "status": "running",
            "message": "Results not ready yet"
        }

    if status == "failed":
        return {
            "status": "failed",
            "error": PIPELINE_STATUS[job_id]["error"]
        }

    return {
        "status": "completed",
        "matched_jobs": PIPELINE_RESULTS.get(job_id, [])
    }



@app.get("/")
def root():
    return {
        "status": "running",
        "message": "Amazon Job Matcher API is live"
    }
