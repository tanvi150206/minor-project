import sqlite3

DATABASE_PATH = "database/study_companion.db"


def create_database():
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            learning_goal TEXT,
            current_level TEXT,
            preferred_difficulty TEXT
        )
    """)
        
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            topic TEXT,
            question TEXT,
            user_answer TEXT,
            correct_answer TEXT,
            is_correct INTEGER,
            difficulty TEXT
        )
    """)
    cursor.execute("PRAGMA table_info(quiz_results)")
    columns = [column[1] for column in cursor.fetchall()]

    if "created_at" not in columns:
        cursor.execute("""
            ALTER TABLE quiz_results
            ADD COLUMN created_at TEXT
        """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_goals (
            student_id INTEGER PRIMARY KEY,
            weekly_quiz_goal INTEGER NOT NULL DEFAULT 10
        )
    """)

    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS personalized_goals (
            student_id INTEGER PRIMARY KEY,
            target_topic TEXT NOT NULL DEFAULT 'General',
            target_accuracy INTEGER NOT NULL DEFAULT 80,
            deadline TEXT,
            preferred_difficulty TEXT NOT NULL DEFAULT 'medium',
            weekly_quiz_target INTEGER NOT NULL DEFAULT 10,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def add_student(name, learning_goal, current_level, preferred_difficulty):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO student_profile
        (name, learning_goal, current_level, preferred_difficulty)
        VALUES (?, ?, ?, ?)
    """, (
        name,
        learning_goal,
        current_level,
        preferred_difficulty
    ))

    connection.commit()
    connection.close()

    print("Student profile saved successfully!")


def get_student():
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM student_profile
        ORDER BY id DESC
        LIMIT 1
    """)

    student = cursor.fetchone()

    connection.close()

    return student

def add_quiz_result(
    student_id,
    topic,
    question,
    user_answer,
    correct_answer,
    is_correct,
    difficulty
):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO quiz_results (
            student_id,
            topic,
            question,
            user_answer,
            correct_answer,
            is_correct,
            difficulty,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (
        student_id,
        topic,
        question,
        user_answer,
        correct_answer,
        is_correct,
        difficulty
    ))

    connection.commit()
    connection.close()

    print("Quiz result saved successfully!")
    
def get_quiz_history(student_id):
    import sqlite3

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            created_at,
            is_correct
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
                correct / total * 100, 1
            )
        })

    return results


def get_weekly_goal(student_id):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute(
        "SELECT weekly_quiz_goal FROM study_goals WHERE student_id = ?",
        (student_id,)
    )
    result = cursor.fetchone()

    if result is None:
        cursor.execute(
            "INSERT INTO study_goals (student_id, weekly_quiz_goal) VALUES (?, ?)",
            (student_id, 10)
        )
        connection.commit()
        goal = 10
    else:
        goal = result[0]

    connection.close()
    return goal


def save_weekly_goal(student_id, weekly_quiz_goal):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO study_goals (student_id, weekly_quiz_goal)
        VALUES (?, ?)
        ON CONFLICT(student_id)
        DO UPDATE SET weekly_quiz_goal = excluded.weekly_quiz_goal
    """, (student_id, weekly_quiz_goal))

    connection.commit()
    connection.close()


def get_personalized_goal(student_id):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT target_topic, target_accuracy, deadline,
               preferred_difficulty, weekly_quiz_target
        FROM personalized_goals
        WHERE student_id = ?
    """, (student_id,))

    row = cursor.fetchone()

    if row is None:
        cursor.execute("""
            INSERT INTO personalized_goals (student_id)
            VALUES (?)
        """, (student_id,))
        connection.commit()

        cursor.execute("""
            SELECT target_topic, target_accuracy, deadline,
                   preferred_difficulty, weekly_quiz_target
            FROM personalized_goals
            WHERE student_id = ?
        """, (student_id,))
        row = cursor.fetchone()

    connection.close()

    return {
        "target_topic": row[0],
        "target_accuracy": row[1],
        "deadline": row[2],
        "preferred_difficulty": row[3],
        "weekly_quiz_target": row[4]
    }


def save_personalized_goal(
    student_id,
    target_topic,
    target_accuracy,
    deadline,
    preferred_difficulty,
    weekly_quiz_target
):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO personalized_goals (
            student_id,
            target_topic,
            target_accuracy,
            deadline,
            preferred_difficulty,
            weekly_quiz_target,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(student_id) DO UPDATE SET
            target_topic = excluded.target_topic,
            target_accuracy = excluded.target_accuracy,
            deadline = excluded.deadline,
            preferred_difficulty = excluded.preferred_difficulty,
            weekly_quiz_target = excluded.weekly_quiz_target,
            updated_at = CURRENT_TIMESTAMP
    """, (
        student_id,
        target_topic,
        target_accuracy,
        deadline,
        preferred_difficulty,
        weekly_quiz_target
    ))

    connection.commit()
    connection.close()

