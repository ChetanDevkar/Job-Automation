import streamlit as st
from modules.resume_parser import validate_resume, extract_text_from_bytes
from modules.resume_analyzer import analyze_resume, SKILL_DICTIONARY
from modules.resume_manager import save_resume, load_active_resume, update_active_resume

def render_resume():
    st.title("Resume Analyzer")
    st.write("Upload your PDF or DOCX resume to extract its text, detect skills and review completeness.")
    st.caption("Resume files and extracted text are stored locally on this computer.")

    uploaded = st.file_uploader(
        "Upload your resume",
        type=["pdf", "docx"],
        help="Maximum file size: 10 MB. Text-based PDF and DOCX files are supported.",
    )

    if uploaded is not None:
        if st.button("Analyze uploaded resume", type="primary"):
            try:
                suffix, file_bytes = validate_resume(uploaded)
                extracted_text = extract_text_from_bytes(file_bytes, suffix)
                report = analyze_resume(extracted_text)
                save_resume(
                    uploaded.name, file_bytes, suffix, extracted_text,
                    report["skills"], report["completeness_score"]
                )
                st.session_state["resume_analysis_message"] = (
                    f"Successfully analyzed {uploaded.name}."
                )
                st.rerun()
            except Exception as exc:
                st.error(f"Could not analyze this resume: {exc}")

    message = st.session_state.pop("resume_analysis_message", None)
    if message:
        st.success(message)

    active = load_active_resume()
    if not active:
        st.info("No resume has been saved yet. Upload a PDF or DOCX resume above.")
        st.markdown(
            "**Supported:** text-based PDF and DOCX. "
            "Scanned PDFs that contain only images need OCR, which is not included in this phase."
        )
        return

    st.divider()
    st.subheader("Current resume")
    st.write(f"**File:** {active['original_filename']}")
    st.write(f"**Uploaded:** {active['uploaded_at']}")

    current_report = analyze_resume(active["extracted_text"])
    m1, m2, m3 = st.columns(3)
    m1.metric("Completeness", f"{current_report['completeness_score']}%")
    m2.metric("Detected skills", len(active["detected_skills"]))
    m3.metric("Word count", f"{current_report['word_count']:,}")

    st.subheader("Completeness report")
    st.progress(current_report["completeness_score"] / 100)
    for label, present in current_report["checks"].items():
        st.write(("✅ " if present else "⚠️ ") + label)
    if current_report["missing_items"]:
        st.warning(
            "Items not detected: " + ", ".join(current_report["missing_items"]) +
            ". Check your resume manually; a missing heading does not necessarily mean the information is absent."
        )
    else:
        st.success("All basic resume sections were detected.")

    st.subheader("Detected technical skills")
    if active["detected_skills"]:
        st.write(", ".join(active["detected_skills"]))
    else:
        st.info("No skills from the built-in skill dictionary were detected.")

    with st.expander("Edit extracted resume text and detected skills"):
        edited_text = st.text_area(
            "Extracted text (you can correct extraction errors)",
            value=active["extracted_text"],
            height=320,
        )
        selected_skills = st.multiselect(
            "Detected skills (edit this list)",
            options=sorted(set(SKILL_DICTIONARY + active["detected_skills"])),
            default=active["detected_skills"],
            help="Select only skills that genuinely appear in your resume or that you can substantiate.",
        )
        if st.button("Save corrections", type="primary"):
            updated_report = analyze_resume(edited_text)
            # Keep the user's manually corrected skills rather than replacing them with automatic detection.
            from modules.resume_manager import update_active_resume
            update_active_resume(
                edited_text, selected_skills, updated_report["completeness_score"]
            )
            st.success("Resume text and detected skills updated.")
            st.rerun()

    with st.expander("View extracted resume text"):
        st.text(active["extracted_text"])

    st.caption(
        "Completeness is a simple section-presence check, not a measure of resume quality "
        "or a guarantee of interview selection."
    )
