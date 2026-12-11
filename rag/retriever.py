
import chromadb
import streamlit as st
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
VECTOR_DB_PATH = "vectorstore"
COLLECTION_NAME = "study_material"


@st.cache_resource
def load_embedding_model():
    return SentenceTransformer(MODEL_NAME)


@st.cache_resource
def load_vector_collection():
    client = chromadb.PersistentClient(path=VECTOR_DB_PATH)
    return client.get_collection(name=COLLECTION_NAME)


model = load_embedding_model()
collection = load_vector_collection()


def search(query, n_results=3):
    query_embedding = model.encode([query])

    results = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=n_results
    )

    return results


if __name__ == "__main__":
    question = input("Ask a question: ")
    results = search(question, n_results=3)

    print("\n==============================")
    print("SEARCH RESULTS")
    print("==============================")

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for i in range(len(documents)):
        print("\n------------------------------")
        print(f"Result {i + 1}")
        print(f"Page: {metadatas[i]['page']}")
        print(f"Distance: {distances[i]:.4f}")
        print("\nText:")
        print(documents[i])
