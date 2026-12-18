# JobPilot — Complete Career Workspace

**Version 1.0.0** · Python · Streamlit · SQLite · Local-first job discovery and application management

JobPilot brings the full job-search workflow into one desktop-friendly workspace: profile and resume preparation, job discovery, explainable matching, resume tailoring, cover-letter drafting, application preparation, tracking, reminders and analytics.

## Main navigation

1. **Overview** — career dashboard, saved-job and application metrics, recent activity and next steps.
2. **My Profile** — contact details, education, skills, certifications, projects and job preferences.
3. **Resume Analyzer** — PDF/DOCX upload, extraction, skill detection, completeness checks and corrections.
4. **Resume Optimizer** — job-description analysis, matched/missing skills, keyword gaps, ATS-readiness estimate, editable summary and resume exports.
5. **Find Jobs** — search the Remotive and Jobicy public job feeds, filter listings and store jobs locally.
6. **Recommended Jobs** — rank saved jobs using explainable resume matching and save opportunities to the tracker.
7. **AI Job Matching** — compare saved resume against discovered roles and inspect the score explanation.
8. **Cover Letter Studio** — draft, edit, save and download job-specific cover letters.
9. **Application Assistant** — prepare editable application responses grounded in resume text; no forms are submitted.
10. **Application Tracker** — manage status, dates, recruiter details, notes and follow-up reminders.
11. **Career Analytics** — view application pipeline, activity over time, job source counts and match averages.
12. **Settings & Data** — theme, local database backup and optional scheduled discovery settings.

## New navigation and workflow

The sidebar is now a single, consistent navigation menu. The Overview page guides users through four simple steps: **Prepare → Discover → Apply → Track**. The same visual design is shared across modules, with a dark/light appearance setting, responsive cards, clearer page headings and a simplified action layout.

## Windows installation

Open Command Prompt in the extracted `AI_Job_Automation` folder:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

If you already have a working `.venv`, activate it and install the updated requirements instead of recreating it.

## Upgrade from an earlier JobPilot ZIP

1. Close the running Streamlit application.
2. Make a backup of your existing `database/jobs.db`, `resume/` and `reports/` folders.
3. Extract this complete ZIP into a **new folder** first and test it.
4. To retain existing records, copy your old `database/jobs.db` into the new project's `database/` folder before the first launch. The schema uses additive `CREATE TABLE IF NOT EXISTS` statements and adds workflow tables without dropping existing records.
5. Copy your old `resume/` and `reports/` contents into the corresponding new folders.
6. Install requirements and run the app.

Do not replace the database with a blank database if you want to retain your previous jobs, profile, resume metadata and matching records.

## Optional automatic job discovery

Open **Settings & Data**, enable automatic discovery and select an interval. JobPilot uses your preferred roles and the public Remotive/Jobicy feeds. The Streamlit process and computer must remain running. Restart JobPilot after changing the scheduler setting. The feature is off by default. Provider availability, rate limits and terms apply; listings should be verified at the original source.

## Local data and privacy

- SQLite database: `database/jobs.db`
- Uploaded resumes: `resume/`
- Generated exports: `reports/`
- Logs: `logs/`
- No paid AI API key is required for core features.
- Public job feeds are contacted only when the user searches or enables scheduled discovery.
- The application assistant prepares content but does not log in to job sites, bypass CAPTCHA or submit applications.

## Important limitations

- Job match and ATS-readiness percentages are heuristic estimates, not hiring probabilities or actual ATS scores.
- Keyword and skill extraction uses a local dictionary and can miss synonyms or context.
- Resume summary and cover-letter drafts are conservative templates. Check every sentence and remove anything that does not accurately describe you.
- Missing keywords do not prove that a candidate lacks a skill.
- Scanned/image-only PDF resumes need OCR, which is not included.
- Remotive and Jobicy are remote-focused feeds and do not guarantee comprehensive India-based on-site/hybrid listings.
- Analytics depend on the applications and dates entered by the user.

## Validation

The delivery includes a lightweight test suite. Run:

```bat
python -m unittest discover -s tests -v
```

Then launch Streamlit and complete the manual checklist:

- [ ] Dashboard and all sidebar destinations open.
- [ ] Existing profile, saved jobs and resume are present after upgrade.
- [ ] Resume upload, extraction and corrections work.
- [ ] Resume optimization and DOCX/PDF exports work.
- [ ] Find Jobs fetches from available providers and handles provider errors.
- [ ] Job matching and Recommended Jobs show score explanations.
- [ ] Cover letter can be generated, edited, saved and downloaded.
- [ ] Application Assistant creates editable draft responses.
- [ ] Application Tracker can add and update applications.
- [ ] Reminders can be added and marked complete.
- [ ] Analytics and database backup work.
- [ ] Dark and light themes are readable.
- [ ] Optional scheduled discovery runs only when enabled and app is running.

---

**JobPilot** — one workspace from resume preparation to application tracking.
