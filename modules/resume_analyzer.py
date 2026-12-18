import re

SKILL_DICTIONARY = [
    "Python", "SQL", "MySQL", "PostgreSQL", "SQLite", "PySpark",
    "Apache Spark", "AWS", "Amazon S3", "AWS Glue", "AWS Lambda",
    "Databricks", "Pandas", "NumPy", "Scikit-learn", "Matplotlib",
    "Seaborn", "Power BI", "Tableau", "Excel", "Git", "GitHub",
    "ETL", "Data Cleaning", "Data Processing", "Data Analysis",
    "Data Visualization", "Machine Learning", "Deep Learning",
    "TensorFlow", "PyTorch", "NLP", "Statistics", "Linux",
    "Docker", "Airflow", "Jupyter", "HTML", "CSS", "Java",
    "JavaScript", "C++", "Flask", "Django", "Streamlit",
]

SECTION_PATTERNS = {
    "Education": r"\b(education|academic background|qualifications)\b",
    "Experience": r"\b(experience|employment|internship|work history)\b",
    "Projects": r"\b(projects|personal projects|academic projects)\b",
    "Certifications": r"\b(certifications|certificates|licenses)\b",
    "Contact information": r"\b(e-mail|email|phone|mobile|contact)\b",
}

def detect_skills(text):
    text_lower = text.lower()
    found = []
    for skill in SKILL_DICTIONARY:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found

def extract_section(text, heading):
    lines = text.splitlines()
    heading_pattern = re.compile(r"^\s*" + re.escape(heading) + r"\s*:?\s*$", re.I)
    section_lines = []
    capturing = False
    known_headings = [
        "education", "experience", "work experience", "internship",
        "projects", "certifications", "skills", "technical skills",
        "summary", "profile", "objective", "achievements",
    ]
    for line in lines:
        clean = line.strip()
        if not clean:
            if capturing:
                section_lines.append("")
            continue
        if heading_pattern.match(clean):
            capturing = True
            continue
        if capturing and any(
            re.fullmatch(re.escape(h) + r"\s*:?", clean, re.I)
            for h in known_headings
        ):
            break
        if capturing:
            section_lines.append(clean)
    return "\n".join(section_lines).strip()

def analyze_resume(text):
    skills = detect_skills(text)
    lower = text.lower()
    sections = {
        label: bool(re.search(pattern, lower))
        for label, pattern in SECTION_PATTERNS.items()
    }
    checks = {
        "Name or heading": len(text.splitlines()) > 0,
        "Contact information": sections["Contact information"],
        "Technical skills": bool(skills),
        "Education section": sections["Education"],
        "Experience or internship section": sections["Experience"],
        "Projects section": sections["Projects"],
        "Certifications section": sections["Certifications"],
    }
    score = round(sum(checks.values()) / len(checks) * 100)
    missing = [name for name, present in checks.items() if not present]
    return {
        "skills": skills,
        "sections": sections,
        "checks": checks,
        "completeness_score": score,
        "missing_items": missing,
        "word_count": len(text.split()),
        "character_count": len(text),
    }
