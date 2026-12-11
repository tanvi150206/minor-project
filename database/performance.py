import sqlite3
import requests
from rag.retriever import search

DATABASE_PATH = "database/study_companion.db"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"


def get_topic_performance(student_id):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            topic,
            COUNT(*) AS total_questions,
            SUM(is_correct) AS correct_answers,
            ROUND(
                100.0 * SUM(is_correct) / COUNT(*),
                1
            ) AS accuracy
        FROM quiz_results
        WHERE student_id = ?
        GROUP BY topic
        ORDER BY accuracy ASC
    """, (student_id,))

    results = cursor.fetchall()

    connection.close()

    return results

def get_weak_topics(student_id, threshold=60):
    results = get_topic_performance(student_id)

    weak_topics = []

    for row in results:
        topic = row[0]
        accuracy = row[3]

        if accuracy < threshold:
            weak_topics.append({
                "topic": topic,
                "accuracy": accuracy
            })

    return weak_topics

def get_adaptive_difficulty(student_id, topic):

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            SUM(is_correct)
        FROM quiz_results
        WHERE student_id = ?
        AND topic = ?
    """, (student_id, topic))

    result = cursor.fetchone()

    connection.close()

    total_questions = result[0]
    correct_answers = result[1] or 0

    if total_questions == 0:
        return None

    accuracy = (correct_answers / total_questions) * 100

    if accuracy < 40:
        return "easy"

    elif accuracy <= 70:
        return "medium"

    else:
        return "hard"
    

def generate_recommendation(student_id):
    from database.database import get_personalized_goal

    # 1. Load the student's latest saved goals
    goal = get_personalized_goal(student_id)

    target_topic = goal["target_topic"]
    target_accuracy = goal["target_accuracy"]
    deadline = goal["deadline"] or "Not set"
    preferred_difficulty = goal["preferred_difficulty"]
    weekly_quiz_target = goal["weekly_quiz_target"]

    # 2. Get quiz performance and weak topics
    weak_topics = get_weak_topics(student_id)

    if weak_topics:
        weak_topic_text = "\n".join(
            f"- {item['topic']}: {item['accuracy']}% accuracy"
            for item in weak_topics
        )
        weakest_topic = weak_topics[0]["topic"]
    else:
        weak_topic_text = "No quiz performance data available yet."
        weakest_topic = target_topic

    # 3. Retrieve material for the saved target topic first
    context_parts = []
    seen_chunks = set()

    for query in [target_topic]:    
        try:
            results = search(query, n_results=3)

            documents = results.get("documents", [[]])
            metadatas = results.get("metadatas", [[]])

            if not documents or not documents[0]:
                continue

            docs = documents[0]
            metadata_list = metadatas[0] if metadatas else []

            for i, document in enumerate(docs):
                if not document or document in seen_chunks:
                    continue

                seen_chunks.add(document)

                metadata = (
                    metadata_list[i]
                    if i < len(metadata_list)
                    else {}
                )

                page = metadata.get("page", "Unknown")

                context_parts.append(
                    f"[Topic: {query} | Page: {page}]\n{document}"
                )

        except Exception as e:
            print(f"Retrieval failed for topic '{query}': {e}")

    if not context_parts:
        return (
            "No relevant study material was found in the uploaded "
            "documents. Upload or index material for this topic, "
            "then try again."
        )

    context = "\n\n".join(context_parts)

    # 4. Build a recommendation using goals, performance and RAG
    prompt = f"""
You are a personalized study assistant.

Use the student's goals and quiz results to personalize the plan.
Use ONLY the supplied study material for academic facts.
Do not invent concepts or claim that unavailable content is in the PDF.

LATEST PERSONALIZED GOALS
Target topic: {target_topic}
Target accuracy: {target_accuracy}%
Deadline: {deadline}
Preferred difficulty: {preferred_difficulty}
Weekly quiz target: {weekly_quiz_target}

QUIZ PERFORMANCE
Weak topics and accuracy:
{weak_topic_text}

Instructions:
1. Focus the entire study plan on the saved target topic: {target_topic}.
   Do not switch to another topic just because its quiz accuracy is lower.
2. Mention weak quiz topics only as a brief secondary note, if relevant.
3. Identify concepts to revise using the supplied material.
4. Suggest practice at the preferred difficulty.
5. Give a realistic study plan leading toward the target accuracy
   and deadline. Do not guarantee a result.
6. Include a weekly practice target based on the student's goal.
7. Mention relevant PDF page numbers when available.
8. If the material does not cover a requested topic, say so.
9. Keep the plan concise, clear and actionable.

UPLOADED STUDY MATERIAL
{context}

PERSONALIZED STUDY PLAN:
"""

    print("\nGenerating personalized recommendation with Qwen2.5 3B...")

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )

    except requests.exceptions.Timeout:
        print("Ollama took too long to respond.")
        return "Recommendation generation timed out."

    except requests.exceptions.ConnectionError:
        print("Could not connect to Ollama.")
        return "Could not connect to Ollama."

    if response.status_code != 200:
        print("\nOllama Error:")
        print("Status Code:", response.status_code)
        print("Response:", response.text)
        return "Error communicating with Ollama."

    recommendation = response.json().get(
        "response",
        "No recommendation was returned."
    )

    return (
        f"Target Topic: {target_topic}\n"
        f"Target Accuracy: {target_accuracy}%\n"
        f"Deadline: {deadline}\n"
        f"Preferred Difficulty: {preferred_difficulty}\n"
        f"Weekly Quiz Target: {weekly_quiz_target}\n\n"
        f"Weak Topics:\n{weak_topic_text}\n\n"
        f"Personalized Study Recommendation:\n{recommendation}"
    )


if __name__ == "__main__":

    student_id = 1

    results = get_topic_performance(student_id)

    print("\n===================================")
    print("STUDENT PERFORMANCE")
    print("===================================")

    if not results:
        print("No quiz results found.")

    else:

        for row in results:

            topic = row[0]
            total = row[1]
            correct = row[2]
            accuracy = row[3]

            print("\nTopic:", topic)
            print("Questions:", total)
            print("Correct:", correct)
            print("Accuracy:", accuracy, "%")

    weak_topics = get_weak_topics(student_id)

    print("\n===================================")
    print("WEAK TOPICS")
    print("===================================")

    if not weak_topics:
        print("No weak topics found.")

    else:
        for topic in weak_topics:
            print(
                f"{topic['topic']} - "
                f"{topic['accuracy']}% accuracy"
            )

    print("\n===================================")
    print("PERSONALIZED STUDY RECOMMENDATION")
    print("===================================")

    recommendation = generate_recommendation(student_id)

    print(recommendation)

def get_overall_performance(student_id):

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total_questions,
            SUM(is_correct) AS correct_answers
        FROM quiz_results
        WHERE student_id = ?
    """, (student_id,))

    result = cursor.fetchone()

    connection.close()

    total_questions = result[0]
    correct_answers = result[1] or 0

    if total_questions == 0:
        accuracy = 0
    else:
        accuracy = round(
            (correct_answers / total_questions) * 100,
            1
        )

    return {
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "accuracy": accuracy
    }


def get_quiz_history(student_id):
    import sqlite3

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT created_at, is_correct
        FROM quiz_results
        WHERE student_id = ?
          AND created_at IS NOT NULL
        ORDER BY created_at ASC, id ASC
    """, (student_id,))

    history = cursor.fetchall()
    connection.close()

    total = 0
    correct = 0
    results = []

    for timestamp, is_correct in history:
        total += 1
        correct += int(is_correct or 0)

        results.append({
            "Attempt": total,
            "Date": timestamp,
            "Accuracy (%)": round(
                (correct / total) * 100, 1
            )
        })

    return results


def get_study_streak(student_id):
    import sqlite3
    from datetime import date, timedelta

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT DISTINCT date(created_at)
        FROM quiz_results
        WHERE student_id = ?
          AND created_at IS NOT NULL
        ORDER BY date(created_at) DESC
    """, (student_id,))

    rows = cursor.fetchall()
    connection.close()

    study_dates = {
        date.fromisoformat(row[0])
        for row in rows
        if row[0]
    }

    if not study_dates:
        return {
            "current_streak": 0,
            "longest_streak": 0,
            "active_days": 0
        }

    # Calculate the longest consecutive streak.
    longest_streak = 0
    running_streak = 0
    previous_day = None

    for study_day in sorted(study_dates):
        if previous_day is not None and (
            study_day - previous_day == timedelta(days=1)
        ):
            running_streak += 1
        else:
            running_streak = 1

        longest_streak = max(longest_streak, running_streak)
        previous_day = study_day

    # A current streak is active if the student studied today
    # or yesterday.
    today = date.today()

    if today in study_dates:
        check_day = today
    elif today - timedelta(days=1) in study_dates:
        check_day = today - timedelta(days=1)
    else:
        check_day = None

    current_streak = 0

    if check_day is not None:
        while check_day in study_dates:
            current_streak += 1
            check_day -= timedelta(days=1)

    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "active_days": len(study_dates)
    }
