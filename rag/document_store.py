
from io import BytesIO
from uuid import uuid4

from docx import Document
from pypdf import PdfReader

from rag.retriever import model, collection


def split_text(text, chunk_size=1000, overlap=200):
    """Split text into overlapping chunks."""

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


def add_uploaded_document(uploaded_file):
    """Extract, embed, and save an uploaded document."""

    filename = uploaded_file.name
    file_bytes = uploaded_file.getvalue()
    filename_lower = filename.lower()

    page_texts = []

    if filename_lower.endswith(".pdf"):
        reader = PdfReader(BytesIO(file_bytes))

        for page_number, page in enumerate(reader.pages, start=1):
            page_texts.append(
                (page_number, page.extract_text() or "")
            )

    elif filename_lower.endswith(".docx"):
        doc = Document(BytesIO(file_bytes))
        text = "\n".join(
            paragraph.text for paragraph in doc.paragraphs
        )
        page_texts.append((1, text))

    elif filename_lower.endswith(".txt"):
        text = file_bytes.decode("utf-8", errors="replace")
        page_texts.append((1, text))

    else:
        raise ValueError("Supported formats: PDF, DOCX, TXT.")

    documents = []
    metadatas = []

    for page_number, text in page_texts:
        chunks = split_text(text)

        for chunk in chunks:
            documents.append(chunk)
            metadatas.append({
                "page": page_number,
                "source": filename
            })

    if not documents:
        raise ValueError(
            f"No readable text found in {filename}. "
            "Scanned PDFs may need OCR."
        )

    embeddings = model.encode(documents).tolist()
    ids = [str(uuid4()) for _ in documents]

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(documents)
