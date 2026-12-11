import pymupdf


def extract_text_from_pdf(pdf_path):
    """
    Extract text from every page of a PDF.
    """

    document = pymupdf.open(pdf_path)

    pages = []

    for page_number, page in enumerate(document):

        text = page.get_text()

        if text.strip():
            pages.append({
                "page": page_number + 1,
                "text": text
            })

    document.close()

    return pages


if __name__ == "__main__":

    pdf_path = "data/document/machine learning.pdf"

    pages = extract_text_from_pdf(pdf_path)

    print(f"Number of pages extracted: {len(pages)}")

    for page in pages[:2]:

        print("\n--------------------")
        print(f"Page: {page['page']}")
        print(page["text"][:1000])