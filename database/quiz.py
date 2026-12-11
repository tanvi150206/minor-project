import requests

from database.database import create_database, get_student, add_quiz_result
from database.performance import get_adaptive_difficulty
from rag.retriever import search

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"


def generate_quiz(topic, difficulty="medium"):

    # Retrieve relevant study material
    results = search(topic, n_results=3)

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    context_parts = []

    for i in range(len(documents)):
        page = metadatas[i]["page"]
        text = documents[i]

        context_parts.append(
            f"[Page {page}]\n{text}"
        )

    context = "\n\n".join(context_parts)

    prompt = f"""
You are a quiz generator for a student.

Generate ONE multiple-choice question using ONLY the
study material provided below.

Topic: {topic}
Difficulty: {difficulty}

Rules:
1. Do not use outside knowledge.
2. Create exactly 4 options: A, B, C, D.
3. Only ONE option must be correct.
4. After the options, write the correct answer.
5. Keep the question appropriate for the requested difficulty.

Use exactly this format:

QUESTION: <question>

A) <option>
B) <option>
C) <option>
D) <option>

CORRECT: <A/B/C/D>

PAGE: <page number>

STUDY MATERIAL:
{context}
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False
        }
    )

    if response.status_code != 200:
        print("Error communicating with Ollama.")
        print(response.text)
        return None

    return response.json()["response"]


def evaluate_answer(question_data, user_answer):

    prompt = f"""
You are evaluating a student's multiple-choice answer.

Quiz:
{question_data}

Student's answer:
{user_answer}

Determine whether the student's answer is correct.

Respond with ONLY one word:

CORRECT

or

INCORRECT
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False
        }
    )

    if response.status_code != 200:
        print("Error communicating with Ollama.")
        return None

    result = response.json()["response"].strip().upper()

    if "CORRECT" in result and "INCORRECT" not in result:
        return 1

    return 0


def get_correct_answer(question_data):

    for line in question_data.splitlines():

        if line.startswith("CORRECT:"):
            return line.replace("CORRECT:", "").strip()

    return "Unknown"


def get_page(question_data):

    for line in question_data.splitlines():

        if line.startswith("PAGE:"):
            return line.replace("PAGE:", "").strip()

    return "Unknown"

def generate_explanation(topic, question_data, correct_answer):

    results = search(topic, n_results=3)

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    context_parts = []

    for i in range(len(documents)):
        page = metadatas[i]["page"]
        text = documents[i]

        context_parts.append(
            f"[Page {page}]\n{text}"
        )

    context = "\n\n".join(context_parts)

    prompt = f"""
You are a study assistant.

A student answered a multiple-choice question incorrectly.

Question:
{question_data}

Correct answer:
{correct_answer}

Explain why the correct answer is right in 2–4 sentences.
Use simple language suitable for a student.
Focus only on the provided study material.
Avoid repeating the question and avoid unnecessary bullet points.
Mention the relevant source page.

Use ONLY the study material provided below.
Do not use outside knowledge.

Give a short and easy-to-understand explanation.

STUDY MATERIAL:
{context}

EXPLANATION:
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )

    if response.status_code != 200:
        print("Error generating explanation.")
        return None

    return response.json()["response"]


if __name__ == "__main__":

    create_database()

    student = get_student()

    if student is None:
        print("No student profile found.")
        print("Please create a student profile first.")
        raise SystemExit

    print("\n===================================")
    print("PERSONALIZED QUIZ")
    print("===================================")

    print(f"Student: {student[1]}")
    print(f"Learning Goal: {student[2]}")
    print(f"Current Level: {student[3]}")
    print(f"Preferred Difficulty: {student[4]}")

    topic = input("\nEnter quiz topic: ").strip()

    adaptive_difficulty = get_adaptive_difficulty(
        student[0],
        topic
    )

    if adaptive_difficulty is None:
        difficulty = student[4].lower()
        print("\nNo previous quiz results for this topic.")
        print(f"Using preferred difficulty: {difficulty}")
    else:
        difficulty = adaptive_difficulty
        print(f"\nYour adaptive quiz difficulty: {difficulty}")

    print("\nGenerating question...")

    question_data = generate_quiz(topic, difficulty)

    if not question_data:
        print("Could not generate a question. Please try again.")
        raise SystemExit

    print("\n===================================")
    print("QUIZ QUESTION")
    print("===================================")

    # Hide the correct answer and page from the student.
    question_lines = []

    for line in question_data.splitlines():
        if line.strip().upper().startswith("CORRECT:"):
            continue
        if line.strip().upper().startswith("PAGE:"):
            continue
        question_lines.append(line)

    print("\n".join(question_lines))

    user_answer = input(
        "\nYour answer (A/B/C/D): "
    ).strip().upper()

    if user_answer not in ["A", "B", "C", "D"]:
        print("Invalid choice. Please run the quiz again and enter A, B, C, or D.")
        raise SystemExit

    correct_answer = get_correct_answer(question_data)
    page = get_page(question_data)

    if correct_answer not in ["A", "B", "C", "D"]:
        print("The generated answer key is invalid. Please try again.")
        raise SystemExit

    result = int(user_answer == correct_answer)

    if result == 1:
        print("\nCorrect! Great job!")
    else:
        print("\nIncorrect!")
        print("Correct answer:", correct_answer)
        print("\nGenerating explanation...")

        explanation = generate_explanation(
            topic,
            question_data,
            correct_answer
        )

        if explanation:
            print("\nExplanation:")
            print(explanation)

    # Save every valid attempt, whether correct or incorrect.
    add_quiz_result(
        student_id=student[0],
        topic=topic,
        question=question_data,
        user_answer=user_answer,
        correct_answer=correct_answer,
        is_correct=result,
        difficulty=difficulty
    )

    print("\nQuiz result saved!")
    print("Source page:", page)
