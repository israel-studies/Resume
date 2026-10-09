"""
Extracts readable text from PDF and DOCX Candidate CV files.
"""

from io import BytesIO

from backend.app.cvs.limits import MAX_CV_FILE_BYTES

PDF_TYPE = "application/pdf"
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
ALLOWED_TYPES = {
    ".pdf": PDF_TYPE,
    ".docx": DOCX_TYPE,
}


class CvValidationError(ValueError):
    """Raised when a CV file or pasted text cannot be accepted."""


def _filename_extension(filename):
    name = (filename or "").lower()
    for extension in ALLOWED_TYPES:
        if name.endswith(extension):
            return extension
    return ""


def extract_file_text(file_bytes, filename):
    if file_bytes is None:
        raise CvValidationError("file or text is required")
    if len(file_bytes) > MAX_CV_FILE_BYTES:
        raise CvValidationError("file is too large")
    extension = _filename_extension(filename)
    if extension not in ALLOWED_TYPES:
        raise CvValidationError("unsupported file type")
    try:
        if extension == ".pdf":
            text = _extract_pdf(file_bytes)
        else:
            text = _extract_docx(file_bytes)
    except CvValidationError:
        raise
    except Exception as exc:
        raise CvValidationError("document cannot be processed") from exc
    if not text.strip():
        raise CvValidationError("document cannot be processed")
    return text.strip(), ALLOWED_TYPES[extension]


def normalize_pasted_text(text):
    from backend.app.cvs.limits import MAX_CV_TEXT_CHARS

    if text is None or not str(text).strip():
        raise CvValidationError("cv text is empty")
    cleaned = str(text).strip()
    if len(cleaned) > MAX_CV_TEXT_CHARS:
        raise CvValidationError("cv text is too long")
    return cleaned


def _extract_pdf(file_bytes):
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)


def _extract_docx(file_bytes):
    from docx import Document

    document = Document(BytesIO(file_bytes))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)
