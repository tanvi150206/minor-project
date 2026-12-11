import chromadb
from sentence_transformers import SentenceTransformer


# -----------------------------
# Configuration
# -----------------------------

MODEL_NAME = "all-MiniLM-L6-v2"

VECTOR_DB_PATH = "vectorstore"

COLLECTION_NAME = "study_material"


# -----------------------------
# Load embedding model
# -----------------------------

print("Loading embedding model...")

model = SentenceTransformer(MODEL_NAME)


# -----------------------------
# Create ChromaDB client
# -----------------------------

client = chromadb.PersistentClient(
    path=VECTOR_DB_PATH
)


# -----------------------------
# Create / get collection
# -----------------------------

collection = client.get_or_create_collection(
    name=COLLECTION_NAME
)


# -----------------------------
# Add chunks to vector database
# -----------------------------

def store_chunks(chunks):

    texts = []

    ids = []

    metadatas = []

    for i, chunk in enumerate(chunks):

        texts.append(chunk["text"])

        ids.append(f"chunk_{i}")

        metadatas.append({
            "page": chunk["page"],
            "source": "machine learning.pdf"
        })


    print(f"Creating embeddings for {len(texts)} chunks...")

    embeddings = model.encode(
        texts,
        show_progress_bar=True
    )


    print("Storing chunks in ChromaDB...")


    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings.tolist(),
        metadatas=metadatas
    )


    print("Successfully stored chunks!")


# -----------------------------
# Test
# -----------------------------

if __name__ == "__main__":

    from loader import extract_text_from_pdf
    from chunker import create_chunks


    pdf_path = "data/document/machine learning.pdf"


    # Step 1: Extract PDF
    pages = extract_text_from_pdf(pdf_path)

    print(f"Pages extracted: {len(pages)}")


    # Step 2: Create chunks
    chunks = create_chunks(pages)

    print(f"Chunks created: {len(chunks)}")


    # Step 3: Store in ChromaDB
    store_chunks(chunks)


    # Step 4: Check database
    print(
        f"Total chunks in database: {collection.count()}"
    )