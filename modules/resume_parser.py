from pathlib import Path
import fitz
from docx import Document

MAX_FILE_SIZE_MB = 10
ALLOWED_EXTENSIONS = {".pdf", ".docx"}

def validate_resume(uploaded_file):
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Please upload a PDF or DOCX file.")
    content = uploaded_file.getvalue()
    if not content:
        raise ValueError("The uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise ValueError(f"File is too large. Maximum allowed size is {MAX_FILE_SIZE_MB} MB.")
    return suffix, content

def extract_text_from_bytes(file_bytes, suffix):
    if suffix == ".pdf":
        text_parts = []
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            for page in pdf:
                text_parts.append(page.get_text("text"))
        extracted = "\n".join(text_parts).strip()
    elif suffix == ".docx":
        import io
        document = Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        table_text = []
        for table in document.tables:
            for row in table.rows:
                table_text.append(" | ".join(cell.text.strip() for cell in row.cells))
        extracted = "\n".join(paragraphs + table_text).strip()
    else:
        raise ValueError("Only PDF and DOCX files are supported.")

    if not extracted:
        raise ValueError(
            "No selectable text was found. This may be a scanned/image-only PDF. "
            "OCR support is not included in this phase."
        )
    return extracted
