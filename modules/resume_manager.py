from pathlib import Path
import json
import re
from config import RESUME_DIR
from database.db import get_connection

def safe_filename(name):
    stem = Path(name).stem
    suffix = Path(name).suffix.lower()
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return (safe_stem or "resume") + suffix

def save_resume(original_filename, file_bytes, suffix, extracted_text, skills, completeness_score):
    filename = safe_filename(original_filename)
    target = RESUME_DIR / filename
    # Avoid overwriting a different uploaded file with the same name.
    if target.exists():
        target = RESUME_DIR / f"{Path(filename).stem}_{__import__('uuid').uuid4().hex[:8]}{suffix}"
    target.write_bytes(file_bytes)

    with get_connection() as conn:
        conn.execute("UPDATE resumes SET is_active=0 WHERE is_active=1")
        cursor = conn.execute(
            """INSERT INTO resumes
               (original_filename, stored_path, file_type, extracted_text,
                detected_skills, completeness_score, is_active)
               VALUES (?, ?, ?, ?, ?, ?, 1)""",
            (
                original_filename,
                str(target),
                suffix.lstrip("."),
                extracted_text,
                json.dumps(skills),
                int(completeness_score),
            ),
        )
        conn.commit()
        return cursor.lastrowid

def load_active_resume():
    with get_connection() as conn:
        row = conn.execute(
            """SELECT * FROM resumes WHERE is_active=1
               ORDER BY uploaded_at DESC, id DESC LIMIT 1"""
        ).fetchone()
    if not row:
        return None
    result = dict(row)
    result["detected_skills"] = json.loads(result["detected_skills"] or "[]")
    return result

def update_active_resume(extracted_text, skills, completeness_score):
    with get_connection() as conn:
        conn.execute(
            """UPDATE resumes SET extracted_text=?, detected_skills=?,
               completeness_score=? WHERE is_active=1""",
            (extracted_text, json.dumps(skills), int(completeness_score)),
        )
        conn.commit()
