import streamlit as st
from modules.resume_manager import load_active_resume
from modules.resume_optimizer import optimize_resume, improve_bullet, build_optimized_text
from modules.resume_export import export_docx, export_pdf
from modules.resume_analyzer import extract_section
from config import REPORTS_DIR

def render_optimizer():
    st.title("Resume Optimizer")
    st.caption("Tailor your existing resume to a role using explainable, local keyword analysis.")
    resume = load_active_resume()
    if not resume:
        st.warning("Upload and save a PDF or DOCX resume in Resume Analyzer before continuing.")
        return
    st.success(f"Active resume: {resume['original_filename']}")
    with st.form("job_description_form"):
        job_title = st.text_input("Target job title", placeholder="e.g. Junior Data Engineer")
        jd = st.text_area("Paste job description", height=260,
            placeholder="Paste the complete job description here...")
        submitted = st.form_submit_button("Analyze and optimize", type="primary", use_container_width=True)
    if submitted:
        try:
            result = optimize_resume(resume["extracted_text"], jd, job_title)
            st.session_state["optimizer_result"] = result
            st.session_state["optimizer_jd"] = jd
            st.session_state["optimizer_title"] = job_title
            st.session_state["optimizer_resume_id"] = resume["id"]
        except Exception as exc:
            st.error(str(exc))
    result = st.session_state.get("optimizer_result")
    if not result: return
    if st.session_state.get("optimizer_resume_id") != resume["id"]:
        st.warning("The active resume has changed. Run the analysis again.")
        return
    st.divider()
    st.subheader("ATS readiness estimate")
    st.metric("Keyword alignment estimate", f"{result['ats_readiness_score']} / 100")
    st.progress(result["ats_readiness_score"] / 100)
    st.caption(result["limitations"])
    a,b,c = st.columns(3)
    a.metric("Matched skills", len(result["matched_skills"]))
    b.metric("Skills to review", len(result["missing_skills"]))
    c.metric("Missing keywords", len(result["missing_keywords"]))
    st.subheader("Job description analysis")
    st.write("**Required / detected skills:**", ", ".join(result["job_analysis"]["required_skills"]) or "None detected")
    st.write("**Preferred / detected skills:**", ", ".join(result["job_analysis"]["preferred_skills"]) or "None detected")
    st.write("**Experience requirements:**")
    if result["job_analysis"]["experience_requirements"]:
        for x in result["job_analysis"]["experience_requirements"]: st.write("• " + x)
    else: st.write("No clear experience requirement line detected.")
    with st.expander("Important job keywords"):
        st.write(", ".join(result["job_analysis"]["keywords"]))
    st.subheader("Skills comparison")
    st.write("**Already present in resume:**", ", ".join(result["matched_skills"]) or "No overlap detected.")
    st.write("**Not detected in resume:**", ", ".join(result["missing_skills"]) or "No missing detected skills.")
    st.warning("Only add a missing skill if you genuinely have it and can explain or demonstrate it.")
    st.write("**Other keywords not detected:**", ", ".join(result["missing_keywords"]) or "None")
    st.subheader("Professional summary suggestion")
    st.caption("Generated from detected resume facts. Review it and edit before accepting.")
    summary = st.text_area("Edit suggested summary", value=result["summary_suggestion"], height=120, key="optimizer_summary")
    accept_summary = st.checkbox("Accept this summary for export", value=False)
    st.subheader("Experience content review")
    if result["weak_content"]:
        for i, line in enumerate(result["weak_content"]):
            with st.expander(f"Review original line {i+1}"):
                st.write("**Original:**", line)
                st.write("**Evidence-first improvement template:**", improve_bullet(line, result["matched_skills"]))
                st.caption("Fill the bracketed part with a true action, tool and outcome. Do not invent numbers.")
    else:
        st.info("No common generic phrases were detected. Review your bullets manually for clear actions and evidence.")
    st.subheader("Experience and project optimization")
    st.caption("Edit the extracted sections directly. Keep only facts you can verify; add tools, actions and outcomes only when they are true.")
    experience_original = extract_section(resume["extracted_text"], "Experience") or extract_section(resume["extracted_text"], "Work Experience")
    projects_original = extract_section(resume["extracted_text"], "Projects")
    exp_col, proj_col = st.columns(2)
    with exp_col:
        st.markdown("**Experience / internship**")
        edited_experience = st.text_area("Edit experience content", value=experience_original, height=180, key="optimizer_experience")
        accept_experience = st.checkbox("Accept edited experience", value=False)
    with proj_col:
        st.markdown("**Projects**")
        edited_projects = st.text_area("Edit project content", value=projects_original, height=180, key="optimizer_projects")
        accept_projects = st.checkbox("Accept edited projects", value=False)
    st.caption("Generic phrases detected in your resume can also be improved below.")
    edited_bullets = []
    for i, line in enumerate(result["weak_content"]):
        default_bullet = improve_bullet(line, result["matched_skills"])
        edited_bullets.append(st.text_area(f"Revised bullet {i+1}", value=default_bullet, height=90, key=f"optimizer_bullet_{i}"))
    accept_bullets = st.checkbox("Accept my edited experience/project bullets for export", value=False)

    st.subheader("Before and after")
    left,right = st.columns(2)
    with left:
        st.markdown("**Original resume**")
        st.text_area("Original", resume["extracted_text"], height=300, disabled=True, key="optimizer_original")
    with right:
        st.markdown("**Proposed export preview**")
        accepted_skills = st.checkbox("Include matched skills section (only skills already in resume)", value=True)
        preview = build_optimized_text(resume["extracted_text"], result,
             {"summary": summary if accept_summary else "", "skills": accepted_skills})
        if accept_experience and edited_experience.strip():
            preview += "\\n\\nEXPERIENCE\\n" + edited_experience.strip()
        if accept_projects and edited_projects.strip():
            preview += "\\n\\nPROJECTS\\n" + edited_projects.strip()
        if accept_bullets and edited_bullets:
            preview += "\\n\\nUSER-EDITED EXPERIENCE / PROJECT BULLETS\\n" + "\\n".join("• " + x.strip() for x in edited_bullets if x.strip())
        st.text_area("Preview", preview, height=300, disabled=True, key="optimizer_preview")
    st.caption("The source resume file is never overwritten. Export creates a separate copy.")
    safe_title = "".join(ch if ch.isalnum() else "_" for ch in (st.session_state.get("optimizer_title") or "resume"))[:40]
    if st.button("Prepare DOCX and PDF exports", type="primary"):
        docx_path = REPORTS_DIR / f"JobPilot_{safe_title}_optimized.docx"
        pdf_path = REPORTS_DIR / f"JobPilot_{safe_title}_optimized.pdf"
        try:
            export_docx(preview, docx_path)
            export_pdf(preview, pdf_path)
            st.session_state["optimizer_exports"] = [str(docx_path), str(pdf_path)]
        except Exception as exc: st.error(f"Export failed: {exc}")
    for path in st.session_state.get("optimizer_exports", []):
        with open(path, "rb") as f:
            st.download_button(f"Download {path.rsplit('.',1)[-1].upper()}",
                f.read(), file_name=path.split("/")[-1].split("\\")[-1],
                mime=("application/vnd.openxmlformats-officedocument.wordprocessingml.document" if path.endswith(".docx") else "application/pdf"))
