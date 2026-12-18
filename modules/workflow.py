"""Application workflow helpers. All data remains in the local SQLite database."""
import re
from datetime import date
from database.db import get_connection

STATUSES = ["Saved", "Applied", "Assessment", "Interview", "Offer", "Rejected", "Withdrawn"]

def log_activity(event, details=""):
    with get_connection() as c:
        c.execute("INSERT INTO activity_log(event, details) VALUES (?,?)", (event, details))

def create_application(company, title, url="", job_id=None, status="Saved", notes=""):
    with get_connection() as c:
        cur=c.execute("""INSERT INTO applications(job_id,company,job_title,job_url,status,notes,applied_date)
                         VALUES(?,?,?,?,?,?,?)""", (job_id,company.strip(),title.strip(),url.strip(),status,notes,
                         date.today().isoformat() if status != "Saved" else ""))
        app_id=cur.lastrowid
    log_activity("Application added", f"{title} at {company}")
    return app_id

def list_applications(search="", status="All"):
    sql="SELECT * FROM applications WHERE 1=1"; args=[]
    if status != "All": sql += " AND status=?"; args.append(status)
    if search.strip():
        term=f"%{search.strip()}%"; sql += " AND (company LIKE ? OR job_title LIKE ?)"; args += [term,term]
    sql += " ORDER BY COALESCE(updated_at,created_at) DESC, id DESC"
    with get_connection() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]

def update_application(app_id, **fields):
    allowed={"status","applied_date","interview_date","recruiter","recruiter_email","notes"}
    values={k:v for k,v in fields.items() if k in allowed}
    if not values: return
    values["updated_at"]="CURRENT_TIMESTAMP"
    sets=[]; args=[]
    for k,v in values.items():
        if k=="updated_at": sets.append("updated_at=CURRENT_TIMESTAMP")
        else: sets.append(f"{k}=?"); args.append(v)
    args.append(app_id)
    with get_connection() as c: c.execute(f"UPDATE applications SET {', '.join(sets)} WHERE id=?",args)

def generate_cover_letter(resume_text, job_description, title, company, style="Professional", name=""):
    """Conservative template: only uses facts supplied by the candidate and job post."""
    skills=[]
    try:
        from modules.resume_analyzer import detect_skills
        skills=detect_skills(resume_text or "")
    except Exception: pass
    skills_text=", ".join(skills[:7]) if skills else "the skills and experience described in my resume"
    name=name.strip() or "[Your Name]"
    opening={
      "Professional": f"I am writing to apply for the {title or '[Job Title]'} position at {company or '[Company]' }.",
      "Confident": f"I would like to be considered for the {title or '[Job Title]'} role at {company or '[Company]'}.",
      "Warm": f"I was pleased to find the {title or '[Job Title]'} opportunity at {company or '[Company]'}, and I am interested in applying."
    }.get(style, "I am writing to apply for the position.")
    jd_terms=[]
    for line in (job_description or "").splitlines():
        line=line.strip(" •\t-")
        if line and len(line.split()) <= 12 and len(line) < 100: jd_terms.append(line)
    focus=', '.join(jd_terms[:3])
    alignment=(f"The role's focus on {focus} is relevant to the areas I am interested in developing further." if focus else "I have reviewed the role requirements and would welcome the opportunity to discuss how my background aligns with them.")
    return f"Dear Hiring Manager,\n\n{opening}\n\nMy resume highlights experience and knowledge in {skills_text}. I aim to bring a careful, practical approach to learning, problem-solving, and contributing to the team.\n\n{alignment}\n\nI would appreciate the opportunity to discuss my application. Thank you for your time and consideration.\n\nSincerely,\n{name}"

def add_reminder(title, due_date, notes="", application_id=None):
    with get_connection() as c:
        c.execute("INSERT INTO reminders(application_id,title,due_date,notes) VALUES(?,?,?,?)",(application_id,title,due_date,notes))

def get_reminders(include_done=False):
    q="SELECT r.*, a.company, a.job_title FROM reminders r LEFT JOIN applications a ON a.id=r.application_id"
    if not include_done: q += " WHERE r.is_done=0"
    q += " ORDER BY r.due_date"
    with get_connection() as c: return [dict(r) for r in c.execute(q).fetchall()]

def mark_reminder_done(reminder_id, done=True):
    with get_connection() as c: c.execute("UPDATE reminders SET is_done=? WHERE id=?",(int(done),reminder_id))
