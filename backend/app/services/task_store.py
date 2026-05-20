import sqlite3
import json
import os
import time
from typing import Optional, Dict, Any, List
from ..config import settings
from ..models import TaskResponse, DocumentAnalysis

DB_PATH = os.path.join(settings.UPLOAD_DIR, "tasks.db")

class TaskStore:
    def __init__(self):
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    error TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    analysis TEXT,
                    chunks TEXT
                )
            """)
            conn.commit()

    def create_task(self, task_id: str) -> Dict[str, Any]:
        now = time.time()
        with self._get_conn() as conn:
            conn.execute(
                "INSERT INTO tasks (task_id, status, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (task_id, "PENDING", now, now)
            )
            conn.commit()
        return {
            "task_id": task_id,
            "status": "PENDING",
            "error": None,
            "created_at": now,
            "updated_at": now,
            "analysis": None
        }

    def update_status(self, task_id: str, status: str, error: Optional[str] = None):
        now = time.time()
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE tasks SET status = ?, error = ?, updated_at = ? WHERE task_id = ?",
                (status, error, now, task_id)
            )
            conn.commit()

    def update_result(self, task_id: str, analysis: DocumentAnalysis, chunks: List[Dict[str, Any]]):
        now = time.time()
        analysis_json = json.dumps(analysis.model_dump())
        chunks_json = json.dumps(chunks)
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE tasks SET status = ?, analysis = ?, chunks = ?, updated_at = ? WHERE task_id = ?",
                ("COMPLETED", analysis_json, chunks_json, now, task_id)
            )
            conn.commit()

    def get_task(self, task_id: str) -> Optional[TaskResponse]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT task_id, status, error, created_at, updated_at, analysis FROM tasks WHERE task_id = ?",
                (task_id,)
            ).fetchone()
            
            if not row:
                return None
            
            analysis = None
            if row["analysis"]:
                analysis = DocumentAnalysis(**json.loads(row["analysis"]))

            return TaskResponse(
                task_id=row["task_id"],
                status=row["status"],
                error=row["error"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                analysis=analysis
            )

    def get_task_chunks(self, task_id: str) -> Optional[List[Dict[str, Any]]]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT chunks FROM tasks WHERE task_id = ?",
                (task_id,)
            ).fetchone()
            if row and row["chunks"]:
                return json.loads(row["chunks"])
            return None

task_store = TaskStore()
