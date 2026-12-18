"""Local, explainable resume-to-job matching. No external AI API is used."""
import json
import re
from collections import Counter

from database.db import get_connection
from modules.resume_analyzer import detect_skills

STOP_WORDS = {
    "about", "above", "after", "again", "against", "also", "among", "and",
    "any", "are", "around", "because", "been", "before", "being", "below",
    "between", "both", "can", "could", "data", "does", "each", "from",
    "have", "having", "into", "into", "job", "more", "most", "must",
    "other", "our", "out", "over", "role", "should", "such", "than",
    "that", "their", "them", "then", "there", "these", "they", "this",
    "those", "through", "under", "using", "very", "was", "were", "what",
    "when", "where", "which", "while", "will", "with", "within", "would",
    "you", "your", "the", "for", "the", "this", "that", "who", "how",
    "work", "working", "experience", "years", "year", "team", "ability",
    "skills", "skill", "required", "requirements", "preferred", "candidate",
}


def _tokens(text):
    words = re.findall(r"[a-z][a-z0-9+#.]{2,}", (text or "").lower())
    return {word for word in words if word not in STOP_WORDS and not word.isdigit()}


def calculate_match(resume_text, resume_skills, job):
    """Return a 0-100 heuristic score and a transparent explanation."""
    resume_skills = list(dict.fromkeys(resume_skills or detect_skills(resume_text or "")))
    job_text = " ".join(str(job.get(key) or "") for key in ("title", "description", "experience_level", "job_type"))
    job_skills = detect_skills(job_text)
    resume_lookup = {s.casefold(): s for s in resume_skills}
    job_lookup = {s.casefold(): s for s in job_skills}
    matched = [job_lookup[key] for key in job_lookup if key in resume_lookup]
    missing = [job_lookup[key] for key in job_lookup if key not in resume_lookup]

    if job_skills:
        skill_score = len(matched) / len(job_skills) * 100
        skill_basis = f"{len(matched)} of {len(job_skills)} detected job skills match"
    else:
        # Avoid pretending that an unstructured listing is a strong match.
        skill_score = 50.0
        skill_basis = "No skills from the built-in dictionary were detected in this listing"

    resume_tokens = _tokens(resume_text)
    job_tokens = _tokens(job_text)
    common = sorted(resume_tokens & job_tokens)
    # Recall-oriented overlap: job-description terms found in the resume.
    keyword_score = (len(common) / len(job_tokens) * 100) if job_tokens else 0.0
    score = round(max(0, min(100, 0.75 * skill_score + 0.25 * keyword_score)))
    explanation = (
        f"Score = 75% skill alignment ({skill_score:.0f}%) + "
        f"25% keyword overlap ({keyword_score:.0f}%). {skill_basis}."
    )
    return {
        "match_score": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "matched_keywords": common[:40],
        "explanation": explanation,
    }


def refresh_job_matches(resume):
    """Recalculate and upsert matches for all active jobs; preserve job records."""
    if not resume:
        return 0
    with get_connection() as conn:
        jobs = conn.execute("SELECT * FROM jobs WHERE is_active=1 ORDER BY id").fetchall()
        for row in jobs:
            job = dict(row)
            result = calculate_match(
                resume.get("extracted_text", ""),
                resume.get("detected_skills", []),
                job,
            )
            conn.execute(
                """INSERT INTO job_matches
                   (job_id, match_score, matched_skills, missing_skills,
                    matched_keywords, explanation, analyzed_at)
                   VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(job_id) DO UPDATE SET
                    match_score=excluded.match_score,
                    matched_skills=excluded.matched_skills,
                    missing_skills=excluded.missing_skills,
                    matched_keywords=excluded.matched_keywords,
                    explanation=excluded.explanation,
                    analyzed_at=CURRENT_TIMESTAMP""",
                (job["id"], result["match_score"], json.dumps(result["matched_skills"]),
                 json.dumps(result["missing_skills"]), json.dumps(result["matched_keywords"]),
                 result["explanation"]),
            )
        conn.commit()
    return len(jobs)


def get_job_matches(min_score=0, source="All sources", search_text="", limit=500):
    sql = """SELECT j.*, m.match_score, m.matched_skills, m.missing_skills,
                    m.matched_keywords, m.explanation, m.analyzed_at
             FROM jobs j JOIN job_matches m ON m.job_id=j.id
             WHERE j.is_active=1 AND m.match_score >= ?"""
    params = [int(min_score)]
    if source and source != "All sources":
        sql += " AND j.source = ?"
        params.append(source)
    if search_text.strip():
        term = f"%{search_text.strip()}%"
        sql += " AND (j.title LIKE ? OR j.company LIKE ?)"
        params.extend([term, term])
    sql += " ORDER BY m.match_score DESC, COALESCE(j.posted_at, '') DESC LIMIT ?"
    params.append(int(limit))
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        for key in ("matched_skills", "missing_skills", "matched_keywords"):
            try:
                item[key] = json.loads(item.get(key) or "[]")
            except (TypeError, json.JSONDecodeError):
                item[key] = []
        results.append(item)
    return results


def get_match_summary():
    with get_connection() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS total, AVG(match_score) AS average,
                      SUM(CASE WHEN match_score >= 70 THEN 1 ELSE 0 END) AS strong
               FROM job_matches m JOIN jobs j ON j.id=m.job_id WHERE j.is_active=1"""
        ).fetchone()
    return {"total": row["total"] or 0, "average": round(row["average"] or 0), "strong": row["strong"] or 0}
