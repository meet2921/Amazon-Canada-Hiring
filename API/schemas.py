from pydantic import BaseModel, EmailStr
from typing import List

class JobMatch(BaseModel):
    title: str
    match_score: float

class ResumeUploadResponse(BaseModel):
    status: str
    job_id: str
