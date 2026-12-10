import re
from io import BytesIO

from docx import Document as DocxDocument
from pypdf import PdfReader


MAX_DOCUMENT_SIZE = 10 * 1024 * 1024
SUPPORTED_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def validate_document(filename: str, content_type: str, size: int) -> str:
    lowered = (filename or "").lower()
    extension = next((item for item in SUPPORTED_TYPES if lowered.endswith(item)), None)
    if extension is None:
        raise ValueError("Unsupported document type. Use PDF, DOCX, or TXT.")
    if size <= 0:
        raise ValueError("The uploaded document is empty.")
    if size > MAX_DOCUMENT_SIZE:
        raise ValueError("Document is too large. Maximum size is 10 MB.")
    return extension


def extract_document(content: bytes, filename: str, extension: str) -> list[dict]:
    try:
        if extension == ".pdf":
            reader = PdfReader(BytesIO(content))
            chunks = []
            for index, page in enumerate(reader.pages, start=1):
                text = clean_text(page.extract_text() or "")
                if text:
                    chunks.append({"reference": f"Page {index}", "text": text})
            return chunks

        if extension == ".docx":
            document = DocxDocument(BytesIO(content))
            chunks = []
            for index, paragraph in enumerate(document.paragraphs, start=1):
                text = clean_text(paragraph.text)
                if text:
                    chunks.append({"reference": f"Paragraph {index}", "text": text})
            return chunks

        return [{"reference": "Full document", "text": clean_text(content.decode("utf-8", errors="replace"))}]
    except Exception as exc:
        raise ValueError("The document could not be parsed or may be corrupted.") from exc


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 1200) -> list[dict]:
    chunks = []
    words = text.split()
    current = []
    for word in words:
        current.append(word)
        if len(" ".join(current)) >= chunk_size:
            chunks.append({"reference": f"Section {len(chunks) + 1}", "text": " ".join(current)})
            current = []
    if current:
        chunks.append({"reference": f"Section {len(chunks) + 1}", "text": " ".join(current)})
    return chunks
