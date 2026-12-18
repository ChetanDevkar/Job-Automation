import streamlit as st
import pandas as pd
from modules.profile_manager import load_profile, DEFAULT_ROLES
from modules.job_sources import fetch_all_sources
from modules.job_search import save_discovered_jobs, get_jobs, count_jobs

def render_jobs():
    st.title("Find Jobs")
    st.write("Discover remote opportunities from public job feeds and save them to your local database.")
    st.caption("Sources: Remotive and Jobicy. Their listings are remote-focused; India-specific on-site/hybrid coverage is not guaranteed.")

    profile = load_profile()
    suggested_roles = profile.get("preferred_roles") or DEFAULT_ROLES

    with st.expander("Search settings", expanded=True):
        roles = st.multiselect(
            "Search job titles / keywords",
            options=sorted(set(suggested_roles + DEFAULT_ROLES)),
            default=suggested_roles[:5],
            help="Search one or more keywords. Each selected keyword is sent separately to the selected public sources.",
        )
        custom_keywords = st.text_input(
            "Additional keywords (comma-separated)",
            placeholder="e.g. junior data analyst, PySpark, ETL",
        )
        max_per_query = st.slider("Maximum listings per source and keyword", 10, 100, 35, 5)
        source_cols = st.columns(2)
        with source_cols[0]:
            use_remotive = st.checkbox("Search Remotive", value=True)
        with source_cols[1]:
            use_jobicy = st.checkbox("Search Jobicy", value=True)

        search_clicked = st.button("Search jobs now", type="primary", use_container_width=True)

    if search_clicked:
        keywords = list(roles)
        keywords.extend([x.strip() for x in custom_keywords.split(",") if x.strip()])
        if not keywords:
            st.warning("Select at least one role or enter a keyword.")
        elif not (use_remotive or use_jobicy):
            st.warning("Select at least one job source.")
        else:
            with st.spinner("Searching public job feeds. This can take a little while..."):
                found, errors = fetch_all_sources(
                    keywords, max_per_query, use_remotive, use_jobicy
                )
                inserted, updated = save_discovered_jobs(found)
            st.session_state["job_search_summary"] = {
                "fetched": len(found), "inserted": inserted,
                "updated": updated, "errors": errors,
            }

    summary = st.session_state.get("job_search_summary")
    if summary:
        st.success(
            f"Search complete: {summary['fetched']} listings received; "
            f"{summary['inserted']} new jobs saved; {summary['updated']} existing jobs refreshed."
        )
        if summary["errors"]:
            with st.expander(f"Source errors ({len(summary['errors'])})"):
                for error in summary["errors"]:
                    st.warning(error)

    st.divider()
    st.subheader(f"Saved job listings ({count_jobs()})")
    jobs = get_jobs()
    if not jobs:
        st.info("No jobs saved yet. Choose your search keywords and select Search jobs now.")
        return

    df = pd.DataFrame(jobs)
    filter_cols = st.columns(3)
    with filter_cols[0]:
        source_values = ["All"] + sorted(df["source"].dropna().unique().tolist())
        source_filter = st.selectbox("Source", source_values)
    with filter_cols[1]:
        remote_filter = st.selectbox("Work mode", ["All", "Remote only"])
    with filter_cols[2]:
        query = st.text_input("Filter saved jobs", placeholder="Search title or company")

    if source_filter != "All":
        df = df[df["source"] == source_filter]
    if remote_filter == "Remote only":
        df = df[df["remote"] == 1]
    if query.strip():
        mask = (
            df["title"].fillna("").str.contains(query, case=False, regex=False)
            | df["company"].fillna("").str.contains(query, case=False, regex=False)
            | df["description"].fillna("").str.contains(query, case=False, regex=False)
        )
        df = df[mask]

    st.caption(f"Showing {len(df)} saved listings. Always verify that a vacancy is still open on its source page.")
    for _, job in df.head(100).iterrows():
        title = str(job["title"] or "Untitled role")
        company = str(job["company"] or "Company not specified")
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(f"{company}  •  {job['location'] or 'Location not specified'}")
            details = [str(job["source"])]
            if job["job_type"]:
                details.append(str(job["job_type"]))
            if job["posted_at"]:
                details.append(str(job["posted_at"]))
            if job["salary"]:
                details.append(str(job["salary"]))
            st.caption(" | ".join(details))
            if job["description"]:
                with st.expander("View description"):
                    st.markdown(str(job["description"])[:12000], unsafe_allow_html=False)
            st.markdown(f"[View original listing / apply]({job['job_url']})")
            if job["source"] == "Remotive":
                st.caption("Source: Remotive — open the original Remotive listing.")
            elif job["source"] == "Jobicy":
                st.caption("Source: Jobicy — open the original Jobicy listing.")
