"""Explainable, local resume optimization; suggestions never add unsupported facts."""
import re
from collections import Counter
from modules.resume_analyzer import detect_skills

STOP = set("""a an and are as at be by for from has have in into is it of on or our the their this to with will you your years year experience role work working candidate required preferred responsibilities qualifications ability""".split())

def _tokens(text):
    return re.findall(r"[a-z][a-z0-9+#.-]{1,}", (text or "").lower())

def analyze_job_description(description):
    text = (description or "").strip()
    if len(text) < 40:
        raise ValueError("Please enter a job description with at least 40 characters.")
    lower = text.lower()
    skills = detect_skills(text)
    lines = [x.strip(" •-\t") for x in text.splitlines() if x.strip()]
    required_markers = ("required", "must have", "requirements", "minimum", "proficiency", "proficient")
    preferred_markers = ("preferred", "nice to have", "good to have", "bonus", "desirable")
    required, preferred = [], []
    for skill in skills:
        positions = [m.start() for m in re.finditer(re.escape(skill.lower()), lower)]
        context = " ".join(lower[max(0,p-90):p+len(skill)+90] for p in positions)
        (preferred if any(k in context for k in preferred_markers) else required).append(skill)
    technical = [s for s in skills if s.lower() in lower]
    experience = []
    for line in lines:
        if re.search(r"\b(\d+\+?\s*(?:-\s*\d+)?\s*years?|fresher|entry.level|internship)\b", line, re.I):
            experience.append(line[:300])
    freq = Counter(t for t in _tokens(text) if t not in STOP and len(t) > 2)
    keywords = [w for w,_ in freq.most_common(30)]
    return {"required_skills": required, "preferred_skills": preferred,
            "technical_requirements": technical, "experience_requirements": experience,
            "keywords": keywords, "word_count": len(text.split())}

def _summary_from_resume(resume_text, job_title, skills):
    # Use only facts explicitly found in the source resume.
    lines = [x.strip() for x in resume_text.splitlines() if x.strip()]
    evidence = []
    for line in lines:
        if any(s.lower() in line.lower() for s in skills):
            evidence.append(line[:240])
    chosen = skills[:8]
    if not chosen and not evidence:
        return "Add a concise summary using only your verified education, projects, experience and skills."
    title = job_title.strip() or "the target role"
    skill_text = ", ".join(chosen) if chosen else "the skills described in the resume"
    return (f"Early-career candidate targeting {title}, with resume-documented knowledge of "
            f"{skill_text}. Focused on applying these skills through the education, projects "
            f"and experience described in the resume.")

def optimize_resume(resume_text, description, job_title=""):
    if not (resume_text or "").strip():
        raise ValueError("Upload and save a resume in Resume Analyzer first.")
    jd = analyze_job_description(description)
    resume_skills = detect_skills(resume_text)
    jd_skills = list(dict.fromkeys(jd["required_skills"] + jd["preferred_skills"]))
    present = [s for s in jd_skills if s.casefold() in {x.casefold() for x in resume_skills}]
    missing = [s for s in jd_skills if s.casefold() not in {x.casefold() for x in resume_skills}]
    resume_tokens = {t for t in _tokens(resume_text) if t not in STOP}
    jd_tokens = {t for t in _tokens(description) if t not in STOP}
    missing_keywords = sorted(jd_tokens - resume_tokens)[:35]
    weak_lines = []
    for line in resume_text.splitlines():
        clean = line.strip(" •-\t")
        if clean and re.search(r"\b(responsible for|worked on|helped with|good knowledge|hardworking|team player)\b", clean, re.I):
            weak_lines.append(clean)
    denominator = max(1, len(jd_skills) + min(10, len(jd_tokens)))
    matched = len(present) + min(10, len(jd_tokens & resume_tokens))
    ats_score = round(100 * matched / denominator)
    summary = _summary_from_resume(resume_text, job_title, resume_skills)
    return {"job_analysis": jd, "resume_skills": resume_skills,
            "matched_skills": present, "missing_skills": missing,
            "missing_keywords": missing_keywords, "weak_content": weak_lines,
            "ats_readiness_score": min(100, ats_score), "summary_suggestion": summary,
            "limitations": "This local keyword-based estimate is not an actual ATS result. Different employers use different systems; formatting, context, relevance and human review are not fully measured. A missing keyword is not proof you lack that skill."}

def improve_bullet(original, target_keywords):
    """Safe editing template; preserves the user's claim and asks them to fill evidence."""
    original = (original or "").strip().lstrip("•- ").strip()
    if not original:
        return ""
    keywords = ", ".join(target_keywords[:3])
    return (f"{original} [Add a truthful action, tool or method, and verified outcome"
            + (f"; include {keywords} only if accurate" if keywords else " only if accurate") + "].")

def build_optimized_text(resume_text, result, accepted):
    sections = []
    if accepted.get("summary"):
        sections += ["PROFESSIONAL SUMMARY", accepted["summary"]]
    sections += ["ORIGINAL RESUME CONTENT", resume_text.strip()]
    if accepted.get("skills") and result["matched_skills"]:
        sections += ["JOB-RELEVANT SKILLS ALREADY IN RESUME", ", ".join(result["matched_skills"])]
    return "\n\n".join(sections)
