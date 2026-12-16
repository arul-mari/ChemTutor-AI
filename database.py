
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "progress.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def initialize_database():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chapter TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                score_percentage REAL NOT NULL,
                attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                student_name TEXT NOT NULL DEFAULT 'Guest'
            )
        """)

        # Migrate an existing database without deleting old results.
        cursor.execute("PRAGMA table_info(quiz_results)")
        columns = [row[1] for row in cursor.fetchall()]

        if "student_name" not in columns:
            cursor.execute("""
                ALTER TABLE quiz_results
                ADD COLUMN student_name TEXT NOT NULL DEFAULT 'Guest'
            """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_quiz_results_student_date
            ON quiz_results (student_name, attempted_at DESC)
        """)

        connection.commit()

    finally:
        connection.close()


def save_quiz_result(
    chapter,
    difficulty,
    total_questions,
    correct_answers,
    score_percentage,
    student_name
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO quiz_results (
                chapter,
                difficulty,
                total_questions,
                correct_answers,
                score_percentage,
                student_name
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            chapter,
            difficulty,
            total_questions,
            correct_answers,
            score_percentage,
            student_name
        ))

        connection.commit()

    finally:
        connection.close()


def get_all_results(student_name):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT chapter, difficulty, total_questions,
                   correct_answers, score_percentage, attempted_at
            FROM quiz_results
            WHERE student_name = ?
            ORDER BY attempted_at DESC
        """, (student_name,))

        return cursor.fetchall()

    finally:
        connection.close()
