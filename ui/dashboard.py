import plotly.express as px
import streamlit as st
from streamlit_calendar import calendar

from database.database import create_database, get_student, get_personalized_goal
from database.performance import (
    get_overall_performance,
    get_topic_performance,
    get_weak_topics
)
from database.performance import get_quiz_history
from database.database import get_weekly_goal, save_weekly_goal
from database.performance import get_study_streak

from rag.generator import generate_answer
from rag.document_store import add_uploaded_document

from database.database import add_quiz_result, get_personalized_goal, save_personalized_goal
from database.performance import get_adaptive_difficulty
from database.performance import generate_recommendation
from database.quiz import (
    generate_quiz,
    get_correct_answer,
    get_page,
    generate_explanation
)
create_database()

student = get_student()

st.set_page_config(
    page_title="Personalized Study Companion",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Personalized Study Companion")

import io
from pypdf import PdfReader
from docx import Document


st.divider()
st.header("📂 Upload Study Documents")

uploaded_files = st.file_uploader(
    "Upload your study materials",
    type=["pdf", "docx", "txt"],
    accept_multiple_files=True,
    help="Upload PDF, Word, or text documents."
)

if uploaded_files:
    for uploaded_file in uploaded_files:
        st.write(f"📄 {uploaded_file.name}")

        if st.button(
            f"Add {uploaded_file.name} to Study Library",
            key=f"add_document_{uploaded_file.name}"
        ):
            try:
                with st.spinner(
                    f"Processing {uploaded_file.name}..."
                ):
                    chunk_count = add_uploaded_document(
                        uploaded_file
                    )

                st.success(
                    f"Added {uploaded_file.name} successfully! "
                    f"Stored {chunk_count} text chunks."
                )

            except Exception as e:
                st.error(
                    f"Could not process {uploaded_file.name}: {e}"
                )


if student is None:
    st.warning("No student profile found.")
    st.stop()

student_id = student[0]
name = student[1]
learning_goal = student[2]
current_level = student[3]
preferred_difficulty = student[4]


st.header("🎯 My Personalized Learning Goals")

current_goal = get_personalized_goal(student_id)

with st.form("personalized_goal_form"):
    target_topic = st.text_input(
        "Topic you want to improve",
        value=current_goal["target_topic"]
    )

    target_accuracy = st.slider(
        "Target quiz accuracy (%)",
        min_value=50,
        max_value=100,
        value=int(current_goal["target_accuracy"]),
        step=5
    )

    deadline = st.date_input(
        "Goal deadline",
        value=(
            __import__("datetime").date.fromisoformat(
                current_goal["deadline"]
            )
            if current_goal["deadline"]
            else __import__("datetime").date.today()
        )
    )

    preferred_difficulty = st.selectbox(
        "Preferred practice difficulty",
        ["easy", "medium", "hard"],
        index=["easy", "medium", "hard"].index(
            current_goal["preferred_difficulty"]
        )
    )

    weekly_quiz_target = st.number_input(
        "Quizzes to complete per week",
        min_value=1,
        max_value=100,
        value=int(current_goal["weekly_quiz_target"])
    )

    save_goal = st.form_submit_button("Save Learning Goals")


if save_goal:
    st.write("DEBUG: Save button submitted")
    st.write("Student ID:", student_id)
    st.write("Topic:", target_topic)

    if not target_topic.strip():
        st.error("Please enter a target topic.")
    else:
        try:
            save_personalized_goal(
                student_id,
                target_topic.strip(),
                int(target_accuracy),
                deadline.isoformat(),
                preferred_difficulty,
                int(weekly_quiz_target)
            )
            st.success("DEBUG: Database save completed")
        except Exception as e:
            st.error(f"Database save failed: {e}")




def select_revision_study(topic):
    st.session_state["revision_topic"] = topic
    st.session_state["revision_action"] = "study"
    st.session_state["study_recommendation_requested"] = True
    st.session_state["show_revision_study"] = True
    st.session_state["show_revision_quiz"] = False
    st.session_state["scroll_to_study"] = True
    st.session_state["generate_revision_study"] = True

    # Clear any stale quiz topic when switching to Study
    st.session_state.pop("revision_quiz_topic", None)
    st.session_state.pop("generate_revision_quiz", None)


def select_revision_quiz(topic):
    st.session_state["revision_topic"] = topic
    st.session_state["revision_action"] = "quiz"
    st.session_state["revision_quiz_topic"] = topic
    st.session_state["show_revision_quiz"] = True
    st.session_state["show_revision_study"] = False
    st.session_state["scroll_to_quiz"] = True

    st.session_state["quiz_topic"] = topic
    st.session_state["generate_revision_quiz"] = True

    # Clear stale quiz results before creating a new quiz
    for key in [
        "quiz_data",
        "quiz_feedback",
        "quiz_submitted",
        "selected_quiz_answer",
    ]:
        st.session_state.pop(key, None)

    # Keep any additional cleanup from your original function here.


st.subheader(f"Welcome, {name}!")

st.write(f"**Learning Goal:** {learning_goal}")
st.write(f"**Current Level:** {current_level}")
st.write(f"**Preferred Difficulty:** {preferred_difficulty}")

# Display personalized learning goals
personal_goal = get_personalized_goal(student_id)

st.subheader("Your Personalized Learning Goals")

st.write("**Target Topic:**", personal_goal["target_topic"])
st.write("**Target Accuracy:**", f'{personal_goal["target_accuracy"]}%')
st.write("**Deadline:**", personal_goal["deadline"] or "Not set")
st.write("**Preferred Difficulty:**", personal_goal["preferred_difficulty"])
st.write("**Weekly Quiz Target:**", personal_goal["weekly_quiz_target"])

stats = get_overall_performance(student_id)


st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Questions Attempted",
        stats["total_questions"]
    )

with col2:
    st.metric(
        "Correct Answers",
        stats["correct_answers"]
    )

with col3:
    st.metric(
        "Overall Accuracy",
        f"{stats['accuracy']}%"
    )

st.divider()

st.subheader("📊 Topic Performance")

topic_results = get_topic_performance(student_id)

if topic_results:

    for row in topic_results:

        topic = row[0]
        total = row[1]
        correct = row[2]
        accuracy = row[3]

        st.write(f"### {topic}")

        st.write(
            f"Questions: {total} | "
            f"Correct: {correct} | "
            f"Accuracy: {accuracy}%"
        )

        st.progress(min(accuracy / 100, 1.0))

else:
    st.info("No quiz results available yet.")

st.divider()

st.subheader("⚠️ Weak Topics")

weak_topics = get_weak_topics(student_id)

if weak_topics:

    for topic in weak_topics:
        st.warning(
            f"{topic['topic']} — "
            f"{topic['accuracy']}% accuracy"
        )

else:
    st.success("No weak topics detected.")

st.divider()

st.subheader("🧠 Ask Your Study Assistant")

question = st.text_input(
    "Ask a question from your study material:"
)

if st.button("Get Answer"):

    if question.strip():

        with st.spinner("Searching your study material..."):

            answer = generate_answer(question)

        st.markdown("### Answer")

        st.write(answer)

    else:

        st.warning("Please enter a question.")

st.divider()

st.markdown(
    '<div id="personalized-quiz"></div>',
    unsafe_allow_html=True
)

st.header("📝 Take a Personalized Quiz")


st.session_state.setdefault(
    "quiz_topic",
    st.session_state.get(
        "revision_quiz_topic",
        "image enhancement"
    )
)

topic = st.text_input(
    "Enter a quiz topic:",
    key="quiz_topic"
)


if st.session_state.pop("scroll_to_quiz", False):
    st.components.v1.html(
        """
        <script>
        window.parent.document
            .getElementById("personalized-quiz")
            ?.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        </script>
        """,
        height=0,
    )

if st.session_state.pop("scroll_to_study", False):
    st.components.v1.html(
        """
        <script>
        window.parent.document
            .getElementById("study-section")
            ?.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        </script>
        """,
        height=0,
    )
if (
    st.session_state.pop("generate_revision_quiz", False)
    or st.button("Generate Quiz", key="generate_quiz_button")
):
    quiz_topic_to_generate = (
        st.session_state.get("revision_quiz_topic")
        if st.session_state.get("revision_action") == "quiz"
        else topic.strip()
    )

    if not quiz_topic_to_generate or not quiz_topic_to_generate.strip():
        st.warning("Please enter a topic.")
    else:
        quiz_topic_to_generate = quiz_topic_to_generate.strip()

        difficulty = get_adaptive_difficulty(
            student_id, quiz_topic_to_generate
        )

        if difficulty is None:
            difficulty = preferred_difficulty.lower()

        with st.spinner("Generating your question..."):
            question_data = generate_quiz(
                quiz_topic_to_generate, difficulty
            )

        if question_data:
            st.session_state["quiz_data"] = question_data
            st.session_state["quiz_topic_current"] = quiz_topic_to_generate
            st.session_state["quiz_difficulty"] = difficulty
            st.session_state["quiz_submitted"] = False
            st.session_state.pop("quiz_feedback", None)
        else:
            st.error("Could not generate a quiz. Please try again.")

if st.session_state.get("quiz_data"):

    question_data = st.session_state["quiz_data"]

    # Hide the correct answer and source page.
    visible_lines = []

    for line in question_data.splitlines():
        cleaned_line = line.strip()

        if cleaned_line.upper().startswith("CORRECT:"):
            continue

        if cleaned_line.upper().startswith("PAGE:"):
            continue

        visible_lines.append(cleaned_line)

    st.subheader("Your Question")

    st.caption(
        f"Difficulty: "
        f"{st.session_state['quiz_difficulty'].title()}"
    )

    # Separate the question and options.
    import re

    question_text = ""
    options = []

    for line in visible_lines:

        if line.upper().startswith("QUESTION:"):
            question_text = line.split(":", 1)[1].strip()

        else:
            matches = re.findall(
                r"(?:^|\s)([ABCD]\)\s*.*?)(?=\s+[ABCD]\)\s*|$)",
                line
            )

            if matches:
                options.extend(
                    match.strip() for match in matches
                )
            elif line:
                options.append(line)

    if question_text:
        st.markdown(f"**{question_text}**")

    for option in options:
        st.write(option)

    selected_answer = st.radio(
        "Choose your answer:",
        options=["A", "B", "C", "D"],
        key="selected_quiz_answer"
    )

    if not st.session_state.get("quiz_submitted"):

        if st.button("Submit Answer", key="submit_quiz_answer"):

            correct_answer = get_correct_answer(question_data)
            page = get_page(question_data)

            if correct_answer not in ["A", "B", "C", "D"]:
                st.error(
                    "The generated answer key is invalid. "
                    "Please generate another question."
                )

            else:
                is_correct = int(
                    selected_answer == correct_answer
                )

                add_quiz_result(
                    student_id=student_id,
                    topic=st.session_state["quiz_topic_current"],
                    question=question_data,
                    user_answer=selected_answer,
                    correct_answer=correct_answer,
                    is_correct=is_correct,
                    difficulty=st.session_state["quiz_difficulty"]
                )

                st.session_state["quiz_feedback"] = {
                    "is_correct": is_correct,
                    "correct_answer": correct_answer,
                    "page": page
                }

                st.session_state["quiz_submitted"] = True
                st.rerun()

    if st.session_state.get("quiz_submitted"):

        feedback = st.session_state["quiz_feedback"]

        if feedback["is_correct"]:
            st.success("Correct! Great job!")

        else:
            st.error("Incorrect.")

            st.markdown(
                 f"**Correct answer: {feedback['correct_answer']}**"
                )

            with st.spinner("Generating an explanation..."):
                explanation = generate_explanation(
                    st.session_state["quiz_topic_current"],
                    question_data,
                    feedback["correct_answer"]
                )

            if explanation:
                st.markdown("**Explanation**")
                st.write(explanation)

        st.caption(f"Source page: {feedback['page']}")

        if st.button("Try Another Question", key="next_quiz"):
            st.session_state.pop("quiz_data", None)
            st.session_state.pop("quiz_feedback", None)
            st.session_state.pop("quiz_submitted", None)
            st.session_state.pop("selected_quiz_answer", None)
            st.rerun()


st.divider()


st.header("🎯 Personalized Study Recommendations")

if st.button("Generate Personalized AI Recommendation",
              key="generate_personalized_ai_recommendation"):
    st.session_state["show_ai_recommendation"] = True

if st.session_state.get("show_ai_recommendation", False):
    with st.spinner("Analyzing your goals, quiz results, and study material..."):
        recommendation = generate_recommendation(student_id)

    st.markdown("### Your Personalized AI Study Plan")
    st.write(recommendation)

# Keep your existing study-generation section below this point.


if (
    st.session_state.get("study_recommendation_requested")
    or st.session_state.get("show_revision_study")
):
    recommended_topic = (
        st.session_state.get("revision_topic")
        or st.session_state.get("recommended_topic", "")
    )
    st.markdown(
        '<div id="study-section"></div>',
        unsafe_allow_html=True
    )

    st.subheader(f"📚 Study: {recommended_topic}")

    
    if (
        st.session_state.pop("generate_revision_study", False)
        or st.button(
            "Generate Study Explanation",
            key="generate_recommended_study",
        )
    ):
        # Keep the existing study-generation code here,
        # exactly as it is in your current file.

        with st.spinner("Retrieving your study material..."):
            study_answer = generate_answer(
                f"Explain {recommended_topic} in simple language. "
                "Cover the main concepts and give an example using "
                "only the provided study material."
            )

        st.markdown("### Study Notes")
        st.write(study_answer)


st.divider()

st.header("📈 Progress Analytics")

topic_results = get_topic_performance(student_id)

if topic_results:
    import pandas as pd

    chart_data = pd.DataFrame(
        [
            {
                "Topic": row[0],
                "Accuracy (%)": float(row[3])
            }
            for row in topic_results
        ]
    )

    
    st.subheader("Accuracy by Topic")

    if not chart_data.empty:
        fig = px.bar(
            chart_data,
            x="Topic",
            y="Accuracy (%)",
            text="Accuracy (%)",
            title="Quiz Accuracy by Topic",
            range_y=[0, 100],
            labels={
                "Topic": "Study Topic",
                "Accuracy (%)": "Accuracy (%)"
            }
        )
    

        fig.update_traces(
            texttemplate="%{text:.1f}%",
            textposition="outside"
        )

        fig.update_layout(
            yaxis=dict(
                range=[0, 100],
                ticksuffix="%",
                dtick=20
            ),
            xaxis=dict(
                tickangle=0
            ),
            showlegend=False
        )

        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Complete a quiz to see topic accuracy.")


    st.subheader("Quiz Statistics")

    stats = get_overall_performance(student_id)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Total Questions",
            stats["total_questions"]
        )

    with col2:
        st.metric(
            "Overall Accuracy",
            f"{stats['accuracy']}%"
        )

else:
    st.info("Complete a quiz to see your progress analytics.")


st.divider()
st.subheader("📈 Progress Over Time")

history = get_quiz_history(student_id)

if history:
    import pandas as pd
    import plotly.express as px

    history_df = pd.DataFrame(history)

    fig = px.line(
        history_df,
        x="Attempt",
        y="Accuracy (%)",
        markers=True,
        hover_data=["Date"],
        title="Cumulative Quiz Accuracy"
    )

    fig.update_layout(
        xaxis_title="Quiz Attempts",
        yaxis_title="Accuracy (%)",
        yaxis=dict(range=[0, 100], dtick=20)
    )

    st.plotly_chart(fig, width="stretch")

    st.caption(
        "This chart shows cumulative accuracy across recorded "
        "quiz attempts with timestamps."
    )
else:
    st.info(
        "Complete a new quiz to start tracking progress over time."
    )


st.divider()
st.header("🎯 Weekly Study Goal")

saved_goal = get_weekly_goal(student_id)

weekly_goal = st.number_input(
    "Set your weekly quiz target",
    min_value=1,
    max_value=100,
    value=saved_goal,
    step=1,
    key="weekly_quiz_goal"
)

if weekly_goal != saved_goal:
    save_weekly_goal(student_id, int(weekly_goal))
    st.rerun()

import sqlite3
from datetime import datetime, timedelta

connection = sqlite3.connect("database/study_companion.db")
cursor = connection.cursor()

cursor.execute("""
    SELECT COUNT(*)
    FROM quiz_results
    WHERE student_id = ?
      AND created_at >= datetime('now', '-7 days')
""", (student_id,))

completed_quizzes = cursor.fetchone()[0]
connection.close()

progress = min(completed_quizzes / weekly_goal, 1.0)

col1, col2 = st.columns(2)

with col1:
    st.metric("Quizzes completed", completed_quizzes)

with col2:
    st.metric("Weekly target", int(weekly_goal))

st.progress(progress)

st.write(
    f"You have completed {completed_quizzes} of "
    f"{int(weekly_goal)} quizzes this week."
)

if completed_quizzes >= weekly_goal:
    st.success("🎉 Weekly goal achieved! Great work!")
else:
    remaining = int(weekly_goal) - completed_quizzes
    st.info(f"Complete {remaining} more quiz attempts to reach your goal.")


st.divider()
st.header("🔥 Your Learning Streak")

streak = get_study_streak(student_id)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Current Streak",
        f"{streak['current_streak']} days"
    )

with col2:
    st.metric(
        "Longest Streak",
        f"{streak['longest_streak']} days"
    )

with col3:
    st.metric(
        "Study Days",
        streak["active_days"]
    )

if streak["current_streak"] > 0:
    st.success(
        f"Great work! You've maintained a "
        f"{streak['current_streak']}-day study streak."
    )
else:
    st.info(
        "Complete a quiz today to start your learning streak!"
    )


st.divider()
st.header("📅 Study Activity Calendar")

import sqlite3
from datetime import datetime

conn = sqlite3.connect("database/study_companion.db")
cursor = conn.cursor()

cursor.execute("""
    SELECT date(created_at), COUNT(*)
    FROM quiz_results
    WHERE student_id = ?
      AND created_at IS NOT NULL
    GROUP BY date(created_at)
    ORDER BY date(created_at)
""", (student_id,))

activity_rows = cursor.fetchall()
conn.close()

events = []

for study_date, quiz_count in activity_rows:
    if study_date:
        events.append({
            "title": f"{quiz_count} quiz"
                     f"{'zes' if quiz_count != 1 else ''}",
            "start": study_date,
            "allDay": True
        })

calendar_options = {
    "initialView": "dayGridMonth",
    "headerToolbar": {
        "left": "prev,next today",
        "center": "title",
        "right": "dayGridMonth,listMonth"
    },
    "height": 600
}

calendar(
    events=events,
    options=calendar_options,
    key="study_activity_calendar"
)

if events:
    st.success(
        f"You have recorded quiz activity on "
        f"{len(events)} different date(s)."
    )
else:
    st.info("Complete a quiz to begin building your study calendar.")


st.divider()
st.header("🗓️ Personalized Daily Revision Plan")

import sqlite3

conn = sqlite3.connect("database/study_companion.db")
cursor = conn.cursor()

cursor.execute("""
    SELECT
        topic,
        COUNT(*) AS total_questions,
        SUM(is_correct) AS correct_answers,
        AVG(is_correct) * 100 AS accuracy
    FROM quiz_results
    WHERE student_id = ?
    GROUP BY topic
    ORDER BY accuracy ASC
""", (student_id,))

topic_results = cursor.fetchall()
conn.close()

if not topic_results:
    st.info("Complete a quiz to generate your revision plan.")
else:
    st.write(
        "Your plan prioritizes topics where you need the most practice."
    )

    revision_plan = []

    for topic, total, correct, accuracy in topic_results:
        accuracy = accuracy or 0

        if accuracy < 50:
            priority = "High"
            task = "Review study notes and practise 5 questions."
        elif accuracy < 75:
            priority = "Medium"
            task = "Revise key concepts and practise 3 questions."
        else:
            priority = "Low"
            task = "Review briefly and attempt 2 challenge questions."

        revision_plan.append({
            "topic": topic,
            "accuracy": round(accuracy, 1),
            "priority": priority,
            "task": task
        })
    # Add the current learning goal if it is missing
    personal_goal = get_personalized_goal(student_id)

    target_topic = (
        personal_goal.get("target_topic")
        if personal_goal
        else None
    )

    if target_topic:
        already_in_plan = any(
            item["topic"].strip().lower()
            == target_topic.strip().lower()
            for item in revision_plan
        )

        if not already_in_plan:
            revision_plan.append({
                "topic": target_topic,
                "accuracy": None,
                "priority": "High",
                "task": (
                    "Start with your current learning goal. "
                    "Study the notes and attempt a quiz to "
                    "establish your initial accuracy."
                )
            })
    for index, item in enumerate(revision_plan):
        accuracy_label = (
            f"{item['accuracy']}% accuracy"
            if item["accuracy"] is not None
            else "Not tested yet"
        )

        with st.expander(
            f"{'🔴' if item['priority'] == 'High' else '🟡' if item['priority'] == 'Medium' else '🟢'} "
            f"{item['topic']} — {accuracy_label}"
        ):
            st.write(f"**Priority:** {item['priority']}")
            st.write(f"**Today's task:** {item['task']}")

            
            col1, col2 = st.columns(2)

            with col1:
                st.button(
                    "📚 Study this topic",
                    key=f"study_revision_{index}",
                    on_click=select_revision_study,
                    args=(item["topic"],),
                    width="stretch",
                )

            with col2:
                st.button(
                    "📝 Practise this topic",
                    key=f"quiz_revision_{index}",
                    on_click=select_revision_quiz,
                    args=(item["topic"],),
                    width="stretch",
                )



    st.caption(
        "Topics with quiz history are prioritized using accuracy "
        "across saved quiz attempts. Your current learning goal is "
        "also included if it has no quiz history yet. "
        "Topics with fewer attempts may have less reliable scores."
    )


st.divider()
st.header("🚀 Start Your Revision")

revision_topic = st.session_state.get("revision_topic")
revision_action = st.session_state.get("revision_action")

if revision_topic:
    st.write(f"**Selected topic:** {revision_topic}")

    
    if revision_action == "study":
        st.success(
            f"Selected {revision_topic}. "
            "Your Study section is ready to generate an explanation."
        )

    elif revision_action == "quiz":
        st.success(
            f"Selected {revision_topic}. "
            "Your Quiz section is ready to generate a question."
        )


    if st.button("Clear selection", key="clear_revision"):
        st.session_state.pop("revision_topic", None)
        st.session_state.pop("revision_action", None)
        st.rerun()
else:
    st.caption(
        "Choose Study this topic or Practise this topic in your "
        "revision plan to select a topic here."
    )
