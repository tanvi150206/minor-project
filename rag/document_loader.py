
from io import BytesIO
from pypdf import PdfReader
from docx import Document


def extract_text(uploaded_file):
    """Extract text from an uploaded PDF, DOCX, or TXT file."""

    filename = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    if filename.endswith(".pdf"):
        reader = PdfReader(BytesIO(file_bytes))
        pages = []

        for page in reader.pages:
            pages.append(page.extract_text() or "")

        text = "\n".join(pages)

    elif filename.endswith(".docx"):
        document = Document(BytesIO(file_bytes))
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    elif filename.endswith(".txt"):
        text = file_bytes.decode("utf-8", errors="replace")

    else:
        raise ValueError("Unsupported document format.")

    if not text.strip():
        raise ValueError(
            f"No readable text found in {uploaded_file.name}. "
            "The PDF may be scanned or image-based."
        )

    return text


def split_text(text, chunk_size=1000, overlap=200):
    """Split extracted text into overlapping chunks."""

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks
