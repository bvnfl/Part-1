import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MentalHealthRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS skill_sessions (
                    id TEXT PRIMARY KEY,
                    skill TEXT NOT NULL CHECK (skill = 'paced_breathing'),
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    status TEXT NOT NULL CHECK (status IN ('active', 'completed', 'stopped')),
                    active_seconds REAL NOT NULL DEFAULT 0 CHECK (active_seconds >= 0),
                    completed_cycles INTEGER NOT NULL DEFAULT 0 CHECK (completed_cycles BETWEEN 0 AND 7),
                    feedback TEXT CHECK (feedback IN ('steadier', 'same', 'less_comfortable')),
                    model_status TEXT
                );
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES skill_sessions(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS user_profile (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    display_name TEXT NOT NULL,
                    current_state TEXT NOT NULL CHECK (current_state IN ('ready', 'low_stimulation', 'review_only')),
                    prefers_reduced_motion INTEGER NOT NULL DEFAULT 0 CHECK (prefers_reduced_motion IN (0, 1)),
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS support_chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
            """)
            connection.execute(
                """
                INSERT OR IGNORE INTO user_profile
                    (id, display_name, current_state, prefers_reduced_motion, updated_at)
                VALUES (1, 'Jordan', 'ready', 0, ?)
                """,
                (utc_now(),),
            )

    @staticmethod
    def _session(row: sqlite3.Row) -> dict[str, object]:
        return dict(row)

    def create_session(self) -> dict[str, object]:
        session_id = f"S-{uuid4().hex[:12]}"
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO skill_sessions (id, skill, started_at, status) VALUES (?, 'paced_breathing', ?, 'active')",
                (session_id, utc_now()),
            )
            row = connection.execute("SELECT * FROM skill_sessions WHERE id = ?", (session_id,)).fetchone()
        return self._session(row)

    def get_session(self, session_id: str) -> dict[str, object]:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM skill_sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise LookupError("Skill session not found")
        return self._session(row)

    def finish_session(
        self,
        session_id: str,
        status: str,
        active_seconds: float,
        completed_cycles: int,
        feedback: str | None,
    ) -> dict[str, object]:
        with self._connect() as connection:
            result = connection.execute(
                """
                UPDATE skill_sessions
                SET ended_at = ?, status = ?, active_seconds = ?, completed_cycles = ?, feedback = ?
                WHERE id = ?
                """,
                (utc_now(), status, round(active_seconds, 2), completed_cycles, feedback, session_id),
            )
            if result.rowcount == 0:
                raise LookupError("Skill session not found")
            row = connection.execute("SELECT * FROM skill_sessions WHERE id = ?", (session_id,)).fetchone()
        return self._session(row)

    def list_sessions(self) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM skill_sessions WHERE status != 'active' ORDER BY started_at DESC"
            ).fetchall()
        return [self._session(row) for row in rows]

    def delete_session(self, session_id: str) -> bool:
        with self._connect() as connection:
            return connection.execute("DELETE FROM skill_sessions WHERE id = ?", (session_id,)).rowcount > 0

    def save_reflection(self, session_id: str, feedback: str | None, reflection: str, source: str) -> str:
        conversation_id = f"C-{uuid4().hex[:12]}"
        created_at = utc_now()
        user_content = f"Session feedback: {feedback or 'skipped'}"
        with self._connect() as connection:
            if connection.execute("SELECT 1 FROM skill_sessions WHERE id = ?", (session_id,)).fetchone() is None:
                raise LookupError("Skill session not found")
            connection.execute(
                "INSERT INTO conversations (id, session_id, created_at) VALUES (?, ?, ?)",
                (conversation_id, session_id, created_at),
            )
            connection.executemany(
                "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                [
                    (conversation_id, "user", user_content, created_at),
                    (conversation_id, "assistant", reflection, created_at),
                ],
            )
            connection.execute("UPDATE skill_sessions SET model_status = ? WHERE id = ?", (source, session_id))
        return conversation_id

    def get_conversation(self, conversation_id: str) -> dict[str, object]:
        with self._connect() as connection:
            conversation = connection.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if conversation is None:
                raise LookupError("Conversation not found")
            messages = connection.execute(
                "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY id",
                (conversation_id,),
            ).fetchall()
        result = dict(conversation)
        result["messages"] = [dict(message) for message in messages]
        return result

    def personalization(self) -> dict[str, object]:
        with self._connect() as connection:
            completed = connection.execute(
                "SELECT COUNT(*) FROM skill_sessions WHERE status = 'completed'"
            ).fetchone()[0]
            stopped = connection.execute(
                "SELECT COUNT(*) FROM skill_sessions WHERE status = 'stopped'"
            ).fetchone()[0]
            recent = connection.execute(
                "SELECT feedback FROM skill_sessions WHERE status != 'active' ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
        usual_skill = "paced_breathing" if completed else None
        suggestion = (
            "Paced breathing is available again if you want it. You can also finish here."
            if completed
            else "Paced breathing is available. You choose whether to begin."
        )
        return {
            "completed_sessions": completed,
            "stopped_sessions": stopped,
            "usual_skill": usual_skill,
            "last_feedback": recent["feedback"] if recent else None,
            "suggestion": suggestion,
        }

    def get_profile(self) -> dict[str, object]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT display_name, current_state, prefers_reduced_motion, updated_at FROM user_profile WHERE id = 1"
            ).fetchone()
        if row is None:
            raise LookupError("User profile not found")
        result = dict(row)
        result["prefers_reduced_motion"] = bool(result["prefers_reduced_motion"])
        return result

    def update_profile(self, display_name: str, current_state: str, prefers_reduced_motion: bool) -> dict[str, object]:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE user_profile
                SET display_name = ?, current_state = ?, prefers_reduced_motion = ?, updated_at = ?
                WHERE id = 1
                """,
                (display_name.strip(), current_state, int(prefers_reduced_motion), utc_now()),
            )
        return self.get_profile()

    def list_chat_messages(self) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT role, content, created_at FROM support_chat_messages ORDER BY id"
            ).fetchall()
        return [dict(row) for row in rows]

    def save_chat_exchange(self, user_content: str, assistant_content: str) -> dict[str, object]:
        created_at = utc_now()
        with self._connect() as connection:
            connection.executemany(
                "INSERT INTO support_chat_messages (role, content, created_at) VALUES (?, ?, ?)",
                [("user", user_content, created_at), ("assistant", assistant_content, created_at)],
            )
        return {"role": "assistant", "content": assistant_content, "created_at": created_at}

