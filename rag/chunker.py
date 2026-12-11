def create_chunks(pages, chunk_size=1000, overlap=200):
    """
    Split extracted page text into overlapping chunks.
    """

    chunks = []

    for page in pages:

        text = page["text"]
        page_number = page["page"]

        start = 0

        while start < len(text):

            end = start + chunk_size

            chunk_text = text[start:end].strip()

            if chunk_text:

                chunks.append({
                    "text": chunk_text,
                    "page": page_number
                })

            start += chunk_size - overlap

    return chunks


if __name__ == "__main__":

    from loader import extract_text_from_pdf

    pdf_path = "data/document/machine learning.pdf"

    pages = extract_text_from_pdf(pdf_path)

    chunks = create_chunks(pages)

    print(f"Total chunks: {len(chunks)}")

    for i, chunk in enumerate(chunks[:3]):

        print("\n====================")
        print(f"Chunk: {i + 1}")
        print(f"Page: {chunk['page']}")
        print(chunk["text"][:500])