import requests
from rag.retriever import search


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"


def generate_answer(question, n_results=3):

    # Step 1: Retrieve relevant chunks
    results = search(question, n_results=n_results)

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    # Step 2: Build context from retrieved chunks
    context_parts = []

    for i in range(len(documents)):
        page = metadatas[i]["page"]
        text = documents[i]

        context_parts.append(
            f"[Page {page}]\n{text}"
        )

    context = "\n\n".join(context_parts)

    # Step 3: Create prompt for Qwen
    prompt = f"""
You are a helpful study assistant.

Answer the student's question using ONLY the information
provided in the context below.

If the answer cannot be found in the context, say:
"I don't know based on the provided study material."

Do not make up information.

Always mention the page number(s) used for the answer.

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:
"""

    # Step 4: Send prompt to local Ollama
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "10m"
        },
        timeout=180
    )

    # Step 5: Check for errors
    if response.status_code != 200:
        print("Error communicating with Ollama.")
        print(response.text)
        return None

    # Step 6: Return generated answer
    answer = response.json()["response"]

    # Add source pages
    source_pages = sorted(set(
        metadatas[i]["page"]
        for i in range(len(metadatas))
    ))

    sources = "\n".join(
        f"- Page {page}" for page in source_pages
    )

    final_answer = f"""
{answer}

Sources:
{sources}
"""

    return final_answer


if __name__ == "__main__":

    question = input("Ask a question: ")

    answer = generate_answer(question)

    print("\n===================================")
    print("RAG ANSWER")
    print("===================================")
    print(answer)