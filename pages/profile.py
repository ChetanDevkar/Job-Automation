import re
import streamlit as st
from modules.profile_manager import (
    load_profile, save_profile, DEFAULT_ROLES, DEFAULT_SKILLS,
    DEFAULT_JOB_TYPES, DEFAULT_EXPERIENCE, DEFAULT_WORK_MODES
)

def render_profile():
    st.title("My Profile")
    st.write("Save your personal details, qualifications, skills and job-search preferences.")
    st.caption("All information is stored locally in your JobPilot SQLite database.")

    profile = load_profile()

    with st.form("profile_form", clear_on_submit=False):
        st.subheader("Personal information")
        c1, c2 = st.columns(2)
        with c1:
            full_name = st.text_input("Full name", value=profile["full_name"], placeholder="Enter your full name")
            email = st.text_input("Email address", value=profile["email"], placeholder="you@example.com")
        with c2:
            phone = st.text_input("Mobile number", value=profile["phone"], placeholder="Enter your mobile number")

        st.divider()
        st.subheader("Education")
        st.caption("Enter one qualification per line, using: Qualification | Institution | Year | Additional details")
        education_text = st.text_area(
            "Education details",
            value="\n".join(profile["education"]),
            placeholder="B.Tech | Your College | 2026 | Computer Science",
            height=100,
            label_visibility="collapsed",
        )

        st.subheader("Technical skills")
        skills_text = st.text_area(
            "Skills (comma-separated)",
            value=", ".join(profile["skills"] or DEFAULT_SKILLS),
            height=100,
            help="Edit the default skills to match your actual abilities.",
        )

        st.subheader("Certifications")
        certifications_text = st.text_area(
            "Certifications (one per line)",
            value="\n".join(profile["certifications"]),
            placeholder="Certification name — issuing organization",
            height=85,
        )

        st.subheader("Projects")
        projects_text = st.text_area(
            "Projects (one per line)",
            value="\n".join(profile["projects"]),
            placeholder="Project name — short description",
            height=85,
        )

        st.divider()
        st.subheader("Job-search preferences")
        roles_text = st.text_area(
            "Preferred job roles (comma-separated)",
            value=", ".join(profile["preferred_roles"] or DEFAULT_ROLES),
            height=100,
        )
        locations_text = st.text_input(
            "Preferred locations (comma-separated)",
            value=", ".join(profile["preferred_locations"] or ["All India", "Remote"]),
            help="Example: All India, Pune, Mumbai, Remote",
        )

        c3, c4 = st.columns(2)
        with c3:
            job_types = st.multiselect(
                "Job types",
                ["Internship", "Full-Time", "Part-Time", "Contract"],
                default=[x for x in profile["job_types"] if x in ["Internship", "Full-Time", "Part-Time", "Contract"]],
            )
            experience_levels = st.multiselect(
                "Experience levels",
                ["Fresher", "Entry-Level", "0-1 years", "1-2 years", "2-3 years"],
                default=[x for x in profile["experience_levels"] if x in ["Fresher", "Entry-Level", "0-1 years", "1-2 years", "2-3 years"]],
            )
        with c4:
            work_modes = st.multiselect(
                "Work modes",
                ["Remote", "Hybrid", "On-site"],
                default=[x for x in profile["work_modes"] if x in ["Remote", "Hybrid", "On-site"]],
            )
            salary_preference = st.text_input(
                "Salary preference",
                value=profile["salary_preference"],
            )

        submitted = st.form_submit_button("Save Profile", type="primary", use_container_width=True)

    if submitted:
        if email.strip() and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
            st.error("Please enter a valid email address, or leave the email field blank.")
        else:
            skills = [item.strip() for item in skills_text.split(",") if item.strip()]
            roles = [item.strip() for item in roles_text.split(",") if item.strip()]
            save_profile({
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "skills": skills,
                "education_text": education_text,
                "certifications_text": certifications_text,
                "projects_text": projects_text,
                "preferred_roles": roles,
                "preferred_locations": [x.strip() for x in locations_text.split(",") if x.strip()],
                "job_types": job_types,
                "experience_levels": experience_levels,
                "work_modes": work_modes,
                "salary_preference": salary_preference,
            })
            st.success("Your profile and job-search preferences have been saved successfully.")
            st.rerun()

    st.divider()
    st.subheader("Saved profile summary")
    refreshed = load_profile()
    a, b, c = st.columns(3)
    a.metric("Skills saved", len(refreshed["skills"]))
    b.metric("Preferred roles", len(refreshed["preferred_roles"]))
    c.metric("Certifications", len(refreshed["certifications"]))
    with st.expander("View saved information"):
        st.write("**Name:**", refreshed["full_name"] or "Not provided")
        st.write("**Email:**", refreshed["email"] or "Not provided")
        st.write("**Phone:**", refreshed["phone"] or "Not provided")
        st.write("**Skills:**", ", ".join(refreshed["skills"]) or "None")
        st.write("**Roles:**", ", ".join(refreshed["preferred_roles"]) or "None")
        st.write("**Locations:**", ", ".join(refreshed["preferred_locations"]) or "None")
