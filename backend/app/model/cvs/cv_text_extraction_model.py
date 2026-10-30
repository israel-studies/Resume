"""
Extracts readable text from PDF and DOCX Candidate CV files.
Also defines how a CV was supplied and the upload size limits.
"""

from io import BytesIO

SOURCE_FILE = "file"
SOURCE_TEXT = "text"
VALID_SOURCES = {SOURCE_FILE, SOURCE_TEXT}

MAX_CV_FILE_BYTES = 5 * 1024 * 1024
MAX_CV_TEXT_CHARS = 100_000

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
    urls = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
        urls.extend(_pdf_link_urls(page))
    return _with_link_urls("\n".join(pages), urls)


def _extract_docx(file_bytes):
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE

    document = Document(BytesIO(file_bytes))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    urls = [
        rel.target_ref
        for rel in document.part.rels.values()
        if rel.reltype == RELATIONSHIP_TYPE.HYPERLINK and rel.is_external
    ]
    return _with_link_urls(text, urls)


def _pdf_link_urls(page):
    """Return URI targets of link annotations. Display text often hides the URL."""
    urls = []
    for ref in page.get("/Annots") or []:
        try:
            annotation = ref.get_object()
            if annotation.get("/Subtype") != "/Link":
                continue
            action = annotation.get("/A")
            action = action.get_object() if action is not None else None
            uri = action.get("/URI") if action is not None else None
        except Exception:
            continue
        if isinstance(uri, bytes):
            uri = uri.decode("utf-8", errors="ignore")
        if uri:
            urls.append(str(uri))
    return urls


def _with_link_urls(text, urls):
    """Append http(s) link targets that the visible text does not already contain."""
    extra = []
    for url in urls:
        cleaned = (url or "").strip()
        if not cleaned.lower().startswith(("http://", "https://")):
            continue
        if cleaned in text or cleaned in extra:
            continue
        extra.append(cleaned)
    if not extra:
        return text
    return text + "\n\nLinks:\n" + "\n".join(extra)
