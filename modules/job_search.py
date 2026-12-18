from database.db import get_connection

def save_discovered_jobs(jobs):
    """Insert or refresh listings. Unique source+source_job_id prevents duplicates."""
    inserted = 0
    updated = 0
    with get_connection() as conn:
        for job in jobs:
            existing = conn.execute(
                "SELECT id FROM jobs WHERE source=? AND source_job_id=?",
                (job["source"], job["source_job_id"]),
            ).fetchone()
            conn.execute(
                """INSERT INTO jobs
                   (source, source_job_id, title, company, location, job_type,
                    experience_level, salary, description, job_url, source_url,
                    posted_at, remote, is_active, discovered_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, CURRENT_TIMESTAMP)
                   ON CONFLICT(source, source_job_id) DO UPDATE SET
                    title=excluded.title, company=excluded.company,
                    location=excluded.location, job_type=excluded.job_type,
                    experience_level=excluded.experience_level,
                    salary=excluded.salary, description=excluded.description,
                    job_url=excluded.job_url, source_url=excluded.source_url,
                    posted_at=excluded.posted_at, remote=excluded.remote,
                    is_active=1""",
                (
                    job["source"], job["source_job_id"], job["title"], job["company"],
                    job["location"], job["job_type"], job["experience_level"],
                    job["salary"], job["description"], job["job_url"],
                    job["source_url"], job["posted_at"], int(job["remote"]),
                ),
            )
            if existing:
                updated += 1
            else:
                inserted += 1
        conn.commit()
    return inserted, updated

def get_jobs(limit=500):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT * FROM jobs WHERE is_active=1
               ORDER BY COALESCE(posted_at, '') DESC, discovered_at DESC
               LIMIT ?""",
            (int(limit),),
        ).fetchall()
    return [dict(row) for row in rows]

def count_jobs():
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM jobs WHERE is_active=1").fetchone()[0]
