"""Public job-source integrations.

Remotive and Jobicy are public remote-job feeds. Their listing URLs and source
attribution are retained in every normalized record. Access is read-only.
"""
from datetime import datetime, timezone
import html
import re
import requests

REQUEST_TIMEOUT = 25
USER_AGENT = "JobPilotLocalJobSearch/0.4 (personal job discovery tool)"
REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
JOBICY_URL = "https://jobicy.com/api/jobs"

def _clean(value):
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(str(x).strip() for x in value if x is not None)
    return html.unescape(re.sub(r"<[^>]+>", " ", str(value))).strip()

def _request_json(url, params=None):
    response = requests.get(
        url,
        params=params or {},
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()

def _parse_remote_flag(location, remote_value=None):
    if isinstance(remote_value, bool):
        return int(remote_value)
    text = (location or "").lower()
    return int(any(term in text for term in ["remote", "worldwide", "anywhere", "work from home"]))

def fetch_remotive(keyword, limit=50):
    """Fetch one keyword query from Remotive's public remote jobs API."""
    data = _request_json(REMOTIVE_URL, {"search": keyword, "limit": min(max(int(limit), 1), 100)})
    jobs = data.get("jobs", []) if isinstance(data, dict) else []
    normalized = []
    for item in jobs:
        job_id = item.get("id")
        url = _clean(item.get("url"))
        if job_id is None or not url:
            continue
        location = _clean(item.get("candidate_required_location") or item.get("location"))
        normalized.append({
            "source": "Remotive",
            "source_job_id": str(job_id),
            "title": _clean(item.get("title")) or "Untitled role",
            "company": _clean(item.get("company_name")),
            "location": location or "Remote (location not specified)",
            "job_type": _clean(item.get("job_type")),
            "experience_level": "",
            "salary": _clean(item.get("salary")),
            "description": _clean(item.get("description")),
            "job_url": url,
            "source_url": url,
            "posted_at": _clean(item.get("publication_date")),
            "remote": 1,
        })
    return normalized

def fetch_jobicy(keyword, limit=50):
    """Fetch recent remote listings from Jobicy's public REST endpoint."""
    data = _request_json(JOBICY_URL, {"count": min(max(int(limit), 1), 100), "tag": keyword})
    jobs = data.get("jobs", []) if isinstance(data, dict) else []
    normalized = []
    for item in jobs:
        job_id = item.get("id")
        url = _clean(item.get("url") or item.get("job_url"))
        if job_id is None or not url:
            continue
        location = _clean(item.get("geo") or item.get("location") or item.get("region"))
        job_type = _clean(item.get("job_type") or item.get("type"))
        normalized.append({
            "source": "Jobicy",
            "source_job_id": str(job_id),
            "title": _clean(item.get("jobTitle") or item.get("title")) or "Untitled role",
            "company": _clean(item.get("companyName") or item.get("company")),
            "location": location or "Remote (location not specified)",
            "job_type": job_type,
            "experience_level": _clean(item.get("jobLevel") or item.get("level")),
            "salary": _clean(item.get("annual薪") or item.get("salary")),
            "description": _clean(item.get("jobDescription") or item.get("description")),
            "job_url": url,
            "source_url": url,
            "posted_at": _clean(item.get("pubDate") or item.get("posted_at") or item.get("date")),
            "remote": _parse_remote_flag(location, True),
        })
    return normalized

def fetch_all_sources(keywords, limit_per_keyword=35, include_remotive=True, include_jobicy=True):
    """Fetch independently; one failing provider does not prevent other results."""
    results = []
    errors = []
    seen_calls = set()
    for keyword in keywords:
        keyword = keyword.strip()
        if not keyword or keyword.lower() in seen_calls:
            continue
        seen_calls.add(keyword.lower())
        if include_remotive:
            try:
                results.extend(fetch_remotive(keyword, limit_per_keyword))
            except Exception as exc:
                errors.append(f"Remotive ({keyword}): {type(exc).__name__}: {exc}")
        if include_jobicy:
            try:
                results.extend(fetch_jobicy(keyword, limit_per_keyword))
            except Exception as exc:
                errors.append(f"Jobicy ({keyword}): {type(exc).__name__}: {exc}")
    return results, errors
