import re

def extract_job_id_from_url(url: str) -> str | None:
    """
    Extracts numeric job ID from Amazon job URL
    Example:
    https://www.amazon.jobs/en/jobs/2462871/... -> 2462871
    """
    if not url:
        return None

    match = re.search(r"/jobs/(\d+)", url)
    return match.group(1) if match else None
