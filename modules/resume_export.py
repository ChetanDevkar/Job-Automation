"""DOCX and PDF export helpers."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import mm
from xml.sax.saxutils import escape

def export_docx(text, path, title="JobPilot Optimized Resume"):
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(.65); sec.bottom_margin = Inches(.65)
    doc.add_heading(title, 0)
    for block in text.split("\n\n"):
        lines = block.splitlines()
        if len(lines) == 1 and lines[0].isupper() and len(lines[0]) < 60:
            doc.add_heading(lines[0].title(), level=1)
        else:
            for line in lines:
                if line.strip(): doc.add_paragraph(line.strip())
    for p in doc.paragraphs:
        for run in p.runs: run.font.size = Pt(10)
    doc.save(path)
    return path

def export_pdf(text, path, title="JobPilot Optimized Resume"):
    styles = getSampleStyleSheet()
    story = [Paragraph(escape(title), styles["Title"]), Spacer(1, 5*mm)]
    for block in text.split("\n\n"):
        lines = block.splitlines()
        if len(lines) == 1 and lines[0].isupper() and len(lines[0]) < 60:
            story.append(Paragraph(escape(lines[0].title()), styles["Heading2"]))
        else:
            for line in lines:
                if line.strip(): story.append(Paragraph(escape(line.strip()), styles["BodyText"]))
        story.append(Spacer(1, 3*mm))
    SimpleDocTemplate(str(path), pagesize=A4, rightMargin=17*mm, leftMargin=17*mm,
                      topMargin=15*mm, bottomMargin=15*mm).build(story)
    return path
