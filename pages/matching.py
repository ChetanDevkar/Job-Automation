import streamlit as st

from modules.job_matcher import get_job_matches, get_match_summary, refresh_job_matches
from modules.resume_manager import load_active_resume


def render_matching():
    st.title("AI Job Matching")
    st.write("Compare your active resume with discovered job listings and rank the closest matches.")
    st.caption("Matching runs locally on your computer. No paid AI service or external AI API is used.")

    resume = load_active_resume()
    if not resume:
        st.warning("Upload and analyze a PDF or DOCX resume in **Resume Analyzer** before calculating matches.")
        st.page_link("app.py", label="Open Resume Analyzer", icon="📄")
        return

    st.info(f"Active resume: **{resume['original_filename']}** · {len(resume['detected_skills'])} detected skills")
    left, right = st.columns([3, 1])
    with left:
        st.write("Recalculate scores after uploading or editing your resume, or after discovering new jobs.")
    with right:
        if st.button("Calculate / refresh matches", type="primary", use_container_width=True):
            with st.spinner("Comparing your resume with discovered jobs..."):
                count = refresh_job_matches(resume)
            st.success(f"Calculated matches for {count:,} active jobs.")
            st.rerun()

    summary = get_match_summary()
    metrics = st.columns(3)
    metrics[0].metric("Jobs analyzed", f"{summary['total']:,}")
    metrics[1].metric("Strong matches (70+)", f"{summary['strong']:,}")
    metrics[2].metric("Average match score", f"{summary['average']}%")

    if summary["total"] == 0:
        st.info("No match results yet. Click **Calculate / refresh matches** after discovering jobs in Find Jobs.")
        return

    st.divider()
    st.subheader("Filter matched jobs")
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        min_score = st.slider("Minimum score", 0, 100, 40, 5)
    with c2:
        sources = ["All sources", "Remotive", "Jobicy"]
        source = st.selectbox("Source", sources)
    with c3:
        search_text = st.text_input("Search title or company", placeholder="e.g. Data Analyst")

    matches = get_job_matches(min_score, source, search_text)
    st.caption(f"Showing {len(matches):,} matching jobs, sorted by score.")
    if not matches:
        st.info("No jobs match these filters. Lower the minimum score or clear the search.")
        return

    for job in matches:
        score = int(job["match_score"])
        heading = f"{score}% · {job['title']} — {job['company'] or 'Company not listed'}"
        with st.expander(heading, expanded=(score >= 70)):
            st.progress(score / 100, text=f"Heuristic match score: {score}/100")
            st.write(f"**Location:** {job['location'] or 'Not specified'}")
            st.write(f"**Source:** {job['source']} · **Job type:** {job['job_type'] or 'Not specified'}")
            st.write(f"**Matched skills:** {', '.join(job['matched_skills']) if job['matched_skills'] else 'No detected skill overlap'}")
            st.write(f"**Skills to review:** {', '.join(job['missing_skills']) if job['missing_skills'] else 'No missing detected skills'}")
            if job["matched_keywords"]:
                st.caption("Additional matching terms: " + ", ".join(job["matched_keywords"][:20]))
            st.caption(job["explanation"])
            st.link_button("Open original job listing", job["job_url"])

    st.divider()
    st.caption(
        "How to read this score: 75% detected-skill alignment + 25% keyword overlap. "
        "It is a transparent heuristic, not a prediction of interview selection, hiring probability, "
        "or employer assessment. Job descriptions may be incomplete, and missing skills should be reviewed manually."
    )
