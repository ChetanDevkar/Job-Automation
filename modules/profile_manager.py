from database.db import get_connection

DEFAULT_ROLES = [
    "Data Analyst", "Junior Data Analyst", "Data Engineer",
    "Junior Data Engineer", "Python Developer", "SQL Developer",
    "PySpark Developer", "Data Science Intern", "Data Analyst Intern",
    "Data Engineering Intern", "Python Developer Intern",
    "Machine Learning Intern", "ETL Developer",
]
DEFAULT_SKILLS = [
    "Python", "SQL", "MySQL", "PySpark", "Apache Spark", "AWS",
    "Pandas", "NumPy", "Scikit-learn", "Git", "GitHub",
    "Data Cleaning", "Data Processing", "Data Analysis", "ETL",
    "Data Visualization", "Excel", "Machine Learning",
]
DEFAULT_JOB_TYPES = ["Internship", "Full-Time"]
DEFAULT_EXPERIENCE = ["Fresher", "Entry-Level", "0-1 years"]
DEFAULT_WORK_MODES = ["Remote", "Hybrid", "On-site"]

def _split_lines(value):
    return [item.strip() for item in (value or "").splitlines() if item.strip()]

def _split_csv(value):
    return [item.strip() for item in (value or "").split(",") if item.strip()]

def load_profile():
    with get_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
        skills = conn.execute(
            "SELECT skill FROM user_skills WHERE user_id = 1 ORDER BY skill"
        ).fetchall()
        education = conn.execute(
            "SELECT qualification, institution, graduation_year, details "
            "FROM education WHERE user_id = 1 ORDER BY id"
        ).fetchall()
        certifications = conn.execute(
            "SELECT certification_name FROM certifications WHERE user_id = 1 ORDER BY id"
        ).fetchall()
        projects = conn.execute(
            "SELECT project_name FROM projects WHERE user_id = 1 ORDER BY id"
        ).fetchall()
        prefs = conn.execute(
            "SELECT * FROM search_preferences WHERE id = 1"
        ).fetchone()

    return {
        "full_name": user["full_name"] if user else "",
        "email": user["email"] if user else "",
        "phone": user["phone"] if user else "",
        "skills": [r["skill"] for r in skills],
        "education": [
            f'{r["qualification"]} | {r["institution"]} | {r["graduation_year"]} | {r["details"]}'.rstrip(" |")
            for r in education
        ],
        "certifications": [r["certification_name"] for r in certifications],
        "projects": [r["project_name"] for r in projects],
        "preferred_roles": _split_csv(prefs["preferred_roles"]) if prefs else [],
        "preferred_locations": _split_csv(prefs["preferred_locations"]) if prefs else ["All India", "Remote"],
        "job_types": _split_csv(prefs["job_types"]) if prefs else DEFAULT_JOB_TYPES,
        "experience_levels": _split_csv(prefs["experience_levels"]) if prefs else DEFAULT_EXPERIENCE,
        "work_modes": _split_csv(prefs["work_modes"]) if prefs else DEFAULT_WORK_MODES,
        "salary_preference": prefs["salary_preference"] if prefs else
            "Prefer disclosed salary; do not exclude undisclosed salary",
    }

def save_profile(data):
    skills = list(dict.fromkeys(s.strip() for s in data.get("skills", []) if s.strip()))
    roles = list(dict.fromkeys(s.strip() for s in data.get("preferred_roles", []) if s.strip()))
    locations = list(dict.fromkeys(s.strip() for s in data.get("preferred_locations", []) if s.strip()))
    education_rows = _split_lines(data.get("education_text", ""))
    certification_rows = _split_lines(data.get("certifications_text", ""))
    project_rows = _split_lines(data.get("projects_text", ""))

    with get_connection() as conn:
        conn.execute(
            """UPDATE users SET full_name=?, email=?, phone=?, updated_at=CURRENT_TIMESTAMP
               WHERE id=1""",
            (data.get("full_name", "").strip(), data.get("email", "").strip(),
             data.get("phone", "").strip())
        )

        conn.execute("DELETE FROM user_skills WHERE user_id=1")
        conn.executemany(
            "INSERT INTO user_skills (user_id, skill) VALUES (1, ?)",
            [(skill,) for skill in skills]
        )

        conn.execute("DELETE FROM education WHERE user_id=1")
        for entry in education_rows:
            parts = [p.strip() for p in entry.split("|", 3)]
            parts += [""] * (4 - len(parts))
            conn.execute(
                """INSERT INTO education
                   (user_id, qualification, institution, graduation_year, details)
                   VALUES (1, ?, ?, ?, ?)""",
                tuple(parts)
            )

        conn.execute("DELETE FROM certifications WHERE user_id=1")
        conn.executemany(
            "INSERT INTO certifications (user_id, certification_name) VALUES (1, ?)",
            [(item,) for item in certification_rows]
        )

        conn.execute("DELETE FROM projects WHERE user_id=1")
        conn.executemany(
            "INSERT INTO projects (user_id, project_name) VALUES (1, ?)",
            [(item,) for item in project_rows]
        )

        conn.execute(
            """UPDATE search_preferences SET
               preferred_roles=?, preferred_locations=?, job_types=?,
               experience_levels=?, work_modes=?, salary_preference=?,
               updated_at=CURRENT_TIMESTAMP WHERE id=1""",
            (
                ", ".join(roles), ", ".join(locations),
                ", ".join(data.get("job_types", [])),
                ", ".join(data.get("experience_levels", [])),
                ", ".join(data.get("work_modes", [])),
                data.get("salary_preference", "").strip(),
            )
        )
        conn.commit()
