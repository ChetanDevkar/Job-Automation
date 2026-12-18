import os, tempfile, unittest
from pathlib import Path

class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import config
        cls.original=config.DATABASE_PATH
        cls.temp=Path(tempfile.mkdtemp())/'test.db'
        config.DATABASE_PATH=cls.temp
        from database.db import initialize_database
        initialize_database()

    @classmethod
    def tearDownClass(cls):
        import config
        config.DATABASE_PATH=cls.original

    def test_application_create_and_update(self):
        from modules.workflow import create_application,list_applications,update_application
        app_id=create_application('Example Co','Junior Analyst','https://example.com',status='Saved')
        update_application(app_id,status='Applied',applied_date='2026-12-18')
        rows=list_applications('Example','Applied')
        self.assertTrue(any(x['id']==app_id and x['status']=='Applied' for x in rows))

    def test_cover_letter_is_generated(self):
        from modules.workflow import generate_cover_letter
        letter=generate_cover_letter('Python SQL project experience','Python SQL data role','Data Analyst','Example')
        self.assertIn('Data Analyst',letter)
        self.assertIn('Python',letter)

    def test_additive_tables_exist(self):
        from database.db import get_connection
        with get_connection() as c:
            names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({'applications','cover_letters','reminders','activity_log','app_settings'}.issubset(names))

    def test_optimizer_and_exports(self):
        from modules.resume_optimizer import optimize_resume
        from modules.resume_export import export_docx, export_pdf
        resume="""CANDIDATE\nEmail: candidate@example.com\nSkills\nPython SQL Pandas\nEducation\nB.Tech\nProjects\nBuilt a data analysis project"""
        result=optimize_resume(resume,"Required Python, SQL and Pandas skills. 0-1 years experience.","Junior Data Analyst")
        self.assertIn('Python',result['matched_skills'])
        folder=Path(tempfile.mkdtemp())
        docx=export_docx(resume,folder/'resume.docx')
        pdf=export_pdf(resume,folder/'resume.pdf')
        self.assertTrue(Path(docx).exists() and Path(pdf).exists())

if __name__=='__main__': unittest.main()
