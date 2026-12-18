import io, json, sqlite3, shutil
from datetime import date, datetime
from pathlib import Path
import pandas as pd
import streamlit as st
from database.db import get_connection
from config import DATABASE_PATH, REPORTS_DIR, APP_VERSION
from modules.profile_manager import load_profile
from modules.resume_manager import load_active_resume
from modules.workflow import (STATUSES, create_application, list_applications, update_application,
    generate_cover_letter, add_reminder, get_reminders, mark_reminder_done, log_activity)


def _metric_row(items):
    cols=st.columns(len(items))
    for col,(label,value,delta) in zip(cols,items):
        col.metric(label,value,delta)

def render_dashboard():
    profile=load_profile(); resume=load_active_resume()
    with get_connection() as c:
        jobs=c.execute("SELECT COUNT(*) FROM jobs WHERE is_active=1").fetchone()[0]
        matches=c.execute("SELECT COUNT(*) FROM job_matches").fetchone()[0]
        apps=c.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        interviews=c.execute("SELECT COUNT(*) FROM applications WHERE status='Interview'").fetchone()[0]
        recent=c.execute("SELECT title,company,location,job_url,posted_at FROM jobs WHERE is_active=1 ORDER BY COALESCE(posted_at,'') DESC LIMIT 5").fetchall()
        activity=c.execute("SELECT event,details,created_at FROM activity_log ORDER BY id DESC LIMIT 6").fetchall()
    st.markdown(f'''<div class="jp-hero"><div class="jp-kicker">YOUR CAREER COMMAND CENTER</div><h1>Good to see you{(', '+profile['full_name'].split()[0]) if profile.get('full_name') else ''}.</h1><p class="jp-muted">A simpler way to discover opportunities, prepare strong applications and stay organized.</p></div>''',unsafe_allow_html=True)
    _metric_row([("Jobs collected",f"{jobs:,}",None),("Job matches",f"{matches:,}",None),("Applications",f"{apps:,}",None),("Interviews",f"{interviews:,}",None)])
    st.markdown("## Your next steps")
    cards=st.columns(3)
    steps=[("01 · Get ready","Add your profile and upload your latest resume.","Open my profile","Profile"),("02 · Find your fit","Search roles and compare jobs with your resume.","Explore jobs","Find Jobs"),("03 · Apply confidently","Tailor your resume, prepare a letter and track progress.","Open applications","Application Tracker")]
    for col,(tag,desc,label,target) in zip(cards,steps):
        with col:
            st.markdown(f'<div class="jp-card"><div class="jp-step">{tag}</div><h3>{tag.split(" · ")[1]}</h3><p class="jp-muted">{desc}</p></div>',unsafe_allow_html=True)
            if st.button(label,key=f"dash_{target}",use_container_width=True): st.session_state.jp_page=target; st.rerun()
    left,right=st.columns([1.25,1])
    with left:
        st.markdown("### Recently discovered jobs")
        if recent:
            for r in recent:
                st.markdown(f"**{r['title']}** · {r['company'] or 'Company not listed'}  \n<small>{r['location'] or 'Location not listed'} · {r['posted_at'] or 'Date not listed'}</small>  \n[Open listing]({r['job_url']})",unsafe_allow_html=True)
                st.divider()
        else: st.info("No jobs yet. Open Find Jobs to collect current listings.")
    with right:
        st.markdown("### Recent activity")
        if activity:
            for a in activity: st.write(f"**{a['event']}**  \n{a['details']}  \n<small>{a['created_at']}</small>",unsafe_allow_html=True)
        else: st.caption("Your activity will appear here.")
    if not resume: st.info("Start by uploading your resume in Resume Analyzer. Job matching and tailoring use this saved resume.")
    st.caption("Job match and ATS readiness scores are local estimates, not hiring probabilities or actual ATS results.")


def render_recommended():
    st.title("Recommended jobs")
    st.caption("Jobs are ranked using the saved resume and explainable local matching. Scores are estimates, not shortlist probabilities.")
    resume=load_active_resume()
    if not resume: st.warning("Upload a resume first, then calculate job matches."); return
    from modules.job_matcher import refresh_job_matches, get_job_matches
    if st.button("Refresh my job matches",type="primary"):
        with st.spinner("Comparing your resume with saved jobs..."): count=refresh_job_matches(resume)
        st.success(f"Updated matches for {count} jobs.")
    min_score=st.slider("Minimum match score",0,100,35,5)
    query=st.text_input("Search role or company")
    matches=get_job_matches(min_score=min_score,search_text=query)
    if not matches: st.info("No matching records yet. Search for jobs and refresh your matches."); return
    st.write(f"Showing {len(matches)} opportunities")
    for job in matches:
        with st.container(border=True):
            a,b=st.columns([4,1]); a.markdown(f"**{job['title']}**  \n{job['company']} · {job['location']}"); b.metric("Match",f"{job['match_score']}%")
            st.caption(job.get("explanation",""))
            if job.get("matched_skills"): st.write("**Skills found:** "+", ".join(job["matched_skills"]))
            if job.get("missing_skills"): st.write("**Skills not detected:** "+", ".join(job["missing_skills"]))
            x,y=st.columns(2)
            with x: st.markdown(f"[View original job]({job['job_url']})")
            with y:
                if st.button("Save to application tracker",key=f"save_match_{job['id']}"):
                    create_application(job['company'],job['title'],job['job_url'],job['id'])
                    st.success("Saved to tracker.")


def render_cover_letter():
    st.title("Cover letter studio")
    st.caption("Create an editable first draft from your saved resume and a job description. Review every statement before using it.")
    resume=load_active_resume(); profile=load_profile()
    if not resume: st.warning("Upload a resume in Resume Analyzer first."); return
    with st.form("cover_letter_form"):
        c1,c2=st.columns(2)
        title=c1.text_input("Target job title",placeholder="Junior Data Analyst")
        company=c2.text_input("Company",placeholder="Company name")
        style=st.selectbox("Writing style",["Professional","Confident","Warm"])
        jd=st.text_area("Job description (optional but recommended)",height=180,placeholder="Paste the job description...")
        submitted=st.form_submit_button("Generate cover letter",type="primary",use_container_width=True)
    if submitted:
        body=generate_cover_letter(resume['extracted_text'],jd,title,company,style,profile.get('full_name',''))
        st.session_state.cover_letter_draft=body
        st.session_state.cover_letter_editor=body
        st.session_state.cover_letter_meta={"title":title,"company":company,"style":style}
    if st.session_state.get("cover_letter_draft"):
        meta=st.session_state.get("cover_letter_meta",{})
        edited=st.text_area("Review and edit your letter",value=st.session_state.cover_letter_draft,height=360,key="cover_letter_editor")
        st.download_button("Download TXT",edited.encode("utf-8"),file_name="JobPilot_Cover_Letter.txt",mime="text/plain")
        from docx import Document
        doc=Document()
        for paragraph in edited.split("\n\n"):
            if paragraph.strip(): doc.add_paragraph(paragraph.strip())
        docx_buffer=io.BytesIO(); doc.save(docx_buffer)
        st.download_button("Download DOCX",docx_buffer.getvalue(),file_name="JobPilot_Cover_Letter.docx",mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        if st.button("Save letter to library",type="primary"):
            with get_connection() as c: c.execute("INSERT INTO cover_letters(job_title,company,style,body) VALUES(?,?,?,?)",(meta.get('title',''),meta.get('company',''),meta.get('style','Professional'),edited))
            log_activity("Cover letter saved",f"{meta.get('title','')} at {meta.get('company','')}")
            st.success("Saved locally.")
    with st.expander("Previously saved letters"):
        with get_connection() as c: rows=c.execute("SELECT id,job_title,company,style,created_at FROM cover_letters ORDER BY id DESC LIMIT 30").fetchall()
        if rows: st.dataframe(pd.DataFrame([dict(r) for r in rows]),use_container_width=True,hide_index=True)
        else: st.caption("No saved letters yet.")


def render_application_assistant():
    st.title("Application assistant")
    st.caption("Prepare application answers and details. You stay in control: this tool never submits an application for you.")
    resume=load_active_resume(); profile=load_profile()
    if not resume: st.info("Upload your resume to ground suggested answers in your actual information."); resume={"extracted_text":""}
    with st.form("application_prep"):
        job=st.text_input("Job title"); company=st.text_input("Company")
        jd=st.text_area("Job description",height=130)
        question=st.text_area("Application question",height=120,placeholder="Why are you interested in this role?")
        go=st.form_submit_button("Prepare answer",type="primary")
    if go:
        text=resume.get("extracted_text","")
        # Avoid making claims: give evidence snippets and a fill-in template.
        snippets=[x.strip(" •-") for x in text.splitlines() if x.strip() and any(w in x.lower() for w in ["project","python","sql","intern","experience","education","built","developed"])][:6]
        evidence=("\n".join(f"- {x}" for x in snippets) if snippets else "- Add a verified project, education or experience example from your resume.")
        q=(question or "Application question").lower()
        if any(k in q for k in ["why", "interest", "motivat"]):
            answer=(f"I am interested in the {job or '[job title]'} opportunity at {company or '[company]'} because it aligns with my career interests and the skills I am building.\n\n"
                    f"Relevant information from my resume:\n{evidence}\n\n[Add a specific, truthful reason this company or role interests you.]")
        elif any(k in q for k in ["experience", "project", "describe", "example"]):
            answer=(f"My relevant background is described in the following resume details:\n{evidence}\n\n"
                    "[Choose one example and explain your own contribution, tools used and verified result. Do not add claims that are not true.]")
        elif any(k in q for k in ["skill", "strength", "technical"]):
            answer=(f"The skills detected in my resume include: {', '.join(__import__('modules.resume_analyzer',fromlist=['detect_skills']).detect_skills(text)) or '[add verified skills]'}.\n\n"
                    f"Supporting resume details:\n{evidence}\n\n[Explain which skills are strongest and give one truthful example.]")
        else:
            answer=(f"Draft response for {job or '[job title]'} at {company or '[company]'}\n\n"
                    f"Relevant details from my resume:\n{evidence}\n\n[Answer the employer's question directly and add a specific example from your own experience.]")
        st.session_state.prepared_answer=answer
        st.session_state.prepared_answer_editor=answer
    if st.session_state.get("prepared_answer"):
        st.text_area("Edit before copying into the employer's form",height=240,key="prepared_answer_editor")
        st.info("Review accuracy and tailor the answer. Complete and submit the employer's form yourself; no login, CAPTCHA or submission automation is performed.")


def render_tracker():
    st.title("Application tracker")
    st.caption("Keep every opportunity, follow-up and interview in one place.")
    with st.expander("＋ Add an application",expanded=False):
        with st.form("add_application"):
            a,b=st.columns(2); company=a.text_input("Company *"); title=b.text_input("Job title *")
            url=st.text_input("Job link"); status=st.selectbox("Current status",STATUSES)
            notes=st.text_area("Notes")
            save=st.form_submit_button("Add to tracker",type="primary")
        if save:
            if not company.strip() or not title.strip(): st.error("Company and job title are required.")
            else: create_application(company,title,url,status=status,notes=notes); st.success("Application added."); st.rerun()
    c1,c2=st.columns([2,1]); search=c1.text_input("Search applications"); filt=c2.selectbox("Filter status",["All"]+STATUSES)
    rows=list_applications(search,filt)
    if rows:
        st.download_button("Export visible applications (CSV)",pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),file_name="JobPilot_Applications.csv",mime="text/csv")
    _metric_row([("Total",len(list_applications())),("Applied",sum(x['status']=='Applied' for x in list_applications())),("Interviews",sum(x['status']=='Interview' for x in list_applications())),("Offers",sum(x['status']=='Offer' for x in list_applications()))])
    if not rows: st.info("No applications match this filter.")
    for item in rows:
        with st.expander(f"{item['job_title']} · {item['company']}  —  {item['status']}"):
            st.markdown(f"[Open job listing]({item['job_url']})" if item['job_url'] else "Job link not provided")
            with st.form(f"edit_app_{item['id']}"):
                status=st.selectbox("Status",STATUSES,index=STATUSES.index(item['status']) if item['status'] in STATUSES else 0)
                x,y=st.columns(2); applied=x.text_input("Applied date (YYYY-MM-DD)",item['applied_date']); interview=y.text_input("Interview date (YYYY-MM-DD)",item['interview_date'])
                x,y=st.columns(2); recruiter=x.text_input("Recruiter",item['recruiter']); email=y.text_input("Recruiter email",item['recruiter_email'])
                notes=st.text_area("Notes",item['notes']); update=st.form_submit_button("Save changes")
            if update:
                update_application(item['id'],status=status,applied_date=applied,interview_date=interview,recruiter=recruiter,recruiter_email=email,notes=notes)
                log_activity("Application updated",f"{item['job_title']} at {item['company']} → {status}"); st.success("Updated."); st.rerun()
    st.divider(); st.subheader("Follow-up reminders")
    with st.form("add_reminder"):
        title=st.text_input("Reminder title",placeholder="Follow up with recruiter")
        due=st.date_input("Due date",value=date.today())
        note=st.text_input("Reminder note")
        add=st.form_submit_button("Add reminder")
    if add and title.strip(): add_reminder(title,due.isoformat(),note); st.success("Reminder added."); st.rerun()
    for r in get_reminders():
        a,b=st.columns([5,1]); a.write(f"**{r['title']}** · {r['due_date']}  \n{r['notes']}")
        if b.button("Done",key=f"rem_done_{r['id']}"): mark_reminder_done(r['id']); st.rerun()


def render_reports():
    st.title("Career analytics")
    with get_connection() as c:
        status=c.execute("SELECT status,COUNT(*) n FROM applications GROUP BY status").fetchall()
        monthly=c.execute("SELECT substr(COALESCE(NULLIF(applied_date,''),created_at),1,7) month,COUNT(*) n FROM applications GROUP BY month ORDER BY month").fetchall()
        matches=c.execute("SELECT AVG(match_score) avg,COUNT(*) n FROM job_matches").fetchone()
        jobs=c.execute("SELECT source,COUNT(*) n FROM jobs WHERE is_active=1 GROUP BY source").fetchall()
    total=sum(r['n'] for r in status); interviews=sum(r['n'] for r in status if r['status']=='Interview'); offers=sum(r['n'] for r in status if r['status']=='Offer')
    _metric_row([("Applications",total),("Interview rate",f"{(interviews/total*100):.1f}%" if total else "—"),("Offer rate",f"{(offers/total*100):.1f}%" if total else "—"),("Average job match",f"{round(matches['avg'] or 0)}%" if matches['n'] else "—")])
    left,right=st.columns(2)
    with left:
        st.subheader("Application pipeline")
        if status: st.bar_chart(pd.DataFrame([dict(r) for r in status]).set_index("status"))
        else: st.caption("Add applications to see your pipeline.")
    with right:
        st.subheader("Applications over time")
        if monthly: st.line_chart(pd.DataFrame([dict(r) for r in monthly]).set_index("month"))
        else: st.caption("Application activity will appear here.")
    st.subheader("Jobs by source")
    if jobs: st.dataframe(pd.DataFrame([dict(r) for r in jobs]),hide_index=True,use_container_width=True)
    st.caption("Conversion metrics are based only on records you enter. Small sample sizes can make percentages unstable.")


def render_settings():
    st.title("Settings & data")
    st.caption("Control your local workspace and protect your project data.")
    st.subheader("Appearance")
    theme=st.radio("Choose theme",["Dark","Light"],horizontal=True,index=0 if st.session_state.get('jp_theme','Dark')=='Dark' else 1,key="theme_setting")
    if theme != st.session_state.get('jp_theme'): st.session_state.jp_theme=theme; st.rerun()
    st.divider(); st.subheader("Local data backup")
    if DATABASE_PATH.exists():
        data=DATABASE_PATH.read_bytes()
        st.download_button("Download database backup",data,file_name=f"jobpilot_backup_{date.today().isoformat()}.db",mime="application/x-sqlite3")
    st.write(f"Database location: `{DATABASE_PATH}`")
    st.write(f"Resume files: `{Path(__file__).resolve().parents[1] / 'resume'}`")
    st.warning("Keep a separate backup of the resume/ and reports/ folders. The database backup alone does not include uploaded documents.")
    st.divider(); st.subheader("Job discovery")
    with get_connection() as c:
        enabled=c.execute("SELECT setting_value FROM app_settings WHERE setting_key='auto_discovery_enabled'").fetchone()[0] == '1'
        hours=int(c.execute("SELECT setting_value FROM app_settings WHERE setting_key='auto_discovery_hours'").fetchone()[0])
    auto=st.checkbox("Enable automatic job discovery while JobPilot is running",value=enabled,help="Uses your preferred roles and the Remotive/Jobicy public feeds. The computer and app must remain running.")
    interval=st.selectbox("Check interval",[6,12,24,48,72],index=[6,12,24,48,72].index(hours) if hours in [6,12,24,48,72] else 2,format_func=lambda x:f"Every {x} hours")
    if st.button("Save discovery settings",type="primary"):
        with get_connection() as c:
            c.execute("INSERT INTO app_settings(setting_key,setting_value) VALUES('auto_discovery_enabled',?) ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value",('1' if auto else '0',))
            c.execute("INSERT INTO app_settings(setting_key,setting_value) VALUES('auto_discovery_hours',?) ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value",(str(interval),))
        st.success("Settings saved. Restart JobPilot to apply scheduler changes.")
    st.caption("Automatic discovery runs only while this computer and JobPilot are running. Restart the app after changing these settings.")
    st.divider(); st.subheader("About JobPilot")
    st.write(f"Version {APP_VERSION} · Local SQLite storage · Free public job feeds · Rule-based matching and resume assistance")
    st.caption("No application is submitted automatically. Always verify job listings on the original provider website.")
