import os
import sqlite3
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    def _create_tables(self):
        cursor = self.conn.cursor()
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(subject_id, name),
                FOREIGN KEY(subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                topic_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                summary TEXT,
                keywords TEXT,
                language TEXT,
                created_at TEXT NOT NULL,
                audio_path TEXT,
                importance_level TEXT,
                FOREIGN KEY(subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES topics(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                difficulty TEXT,
                topic_tag TEXT,
                mastered INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(note_id) REFERENCES notes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS quizzes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                quiz_type TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(note_id) REFERENCES notes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS recordings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER,
                recording_path TEXT NOT NULL,
                duration REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(note_id) REFERENCES notes(id) ON DELETE SET NULL
            );
            """
        )
        self.conn.commit()

    def add_subject(self, name: str):
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute(
            "INSERT OR IGNORE INTO subjects (name, created_at) VALUES (?, ?)",
            (name.strip(), now),
        )
        self.conn.commit()
        return cursor.lastrowid or self.get_subject_id(name)

    def add_topic(self, subject_id: int, name: str):
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute(
            "INSERT OR IGNORE INTO topics (subject_id, name, created_at) VALUES (?, ?, ?)",
            (subject_id, name.strip(), now),
        )
        self.conn.commit()
        return cursor.lastrowid or self.get_topic_id(subject_id, name)

    def get_subjects(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name FROM subjects ORDER BY name")
        return cursor.fetchall()

    def get_topics(self, subject_id: int):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name FROM topics WHERE subject_id = ? ORDER BY name", (subject_id,))
        return cursor.fetchall()

    def get_subject_id(self, name: str):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id FROM subjects WHERE name = ?", (name.strip(),))
        row = cursor.fetchone()
        return row[0] if row else None

    def get_topic_id(self, subject_id: int, name: str):
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id FROM topics WHERE subject_id = ? AND name = ?",
            (subject_id, name.strip()),
        )
        row = cursor.fetchone()
        return row[0] if row else None

    def save_note(self, subject_id: int, topic_id: int, title: str, content: str, summary: str, keywords: str, language: str, audio_path: str, importance_level: str):
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute(
            "INSERT INTO notes (subject_id, topic_id, title, content, summary, keywords, language, created_at, audio_path, importance_level) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (subject_id, topic_id, title.strip(), content.strip(), summary.strip(), keywords.strip(), language, now, audio_path, importance_level),
        )
        self.conn.commit()
        return cursor.lastrowid

    def save_flashcard(self, note_id: int, question: str, answer: str, difficulty: str, topic_tag: str):
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute(
            "INSERT INTO flashcards (note_id, question, answer, difficulty, topic_tag, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (note_id, question.strip(), answer.strip(), difficulty, topic_tag.strip(), now),
        )
        self.conn.commit()
        return cursor.lastrowid

    def save_quiz(self, note_id: int, title: str, quiz_type: str, content: str):
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute(
            "INSERT INTO quizzes (note_id, title, quiz_type, content, created_at) VALUES (?, ?, ?, ?, ?)",
            (note_id, title.strip(), quiz_type, content.strip(), now),
        )
        self.conn.commit()
        return cursor.lastrowid

    def save_recording(self, recording_path: str, duration: float, note_id: int = None):
        cursor = self.conn.cursor()
        now = datetime.utcnow().isoformat()
        cursor.execute(
            "INSERT INTO recordings (note_id, recording_path, duration, created_at) VALUES (?, ?, ?, ?)",
            (note_id, recording_path, duration, now),
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_recent_notes(self, limit: int = 10):
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT n.id, s.name, t.name, n.title, n.summary, n.created_at FROM notes n JOIN subjects s ON n.subject_id = s.id JOIN topics t ON n.topic_id = t.id ORDER BY n.created_at DESC LIMIT ?",
            (limit,)
        )
        return cursor.fetchall()

    def get_note_by_id(self, note_id: int):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        return cursor.fetchone()

    def get_flashcards(self, topic_tag: str = None, mastered_only: bool = False):
        cursor = self.conn.cursor()
        query = "SELECT id, question, answer, difficulty, topic_tag, mastered FROM flashcards"
        filters = []
        params = []
        if topic_tag:
            filters.append("topic_tag = ?")
            params.append(topic_tag)
        if mastered_only:
            filters.append("mastered = 1")
        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY created_at DESC"
        cursor.execute(query, params)
        return cursor.fetchall()

    def search_items(self, search_term: str):
        cursor = self.conn.cursor()
        term = f"%{search_term.strip()}%"
        cursor.execute(
            "SELECT id, title, summary, keywords FROM notes WHERE title LIKE ? OR content LIKE ? OR summary LIKE ? OR keywords LIKE ? ORDER BY created_at DESC",
            (term, term, term, term),
        )
        return cursor.fetchall()

    def close(self):
        self.conn.close()
