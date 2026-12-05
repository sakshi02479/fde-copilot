import sqlite3
from pathlib import Path

from data.sample.demo_data import fde_profile, projects, tasks
from database.models import FDEProfile, Project, Task, TaskStatus

DEFAULT_DB_PATH = "data/fde_workspace.sqlite"


class WorkspaceStore:
    """SQLite persistence for FDE profile, projects, and tasks."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_if_empty()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS profile (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    data TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    data TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    data TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _seed_if_empty(self) -> None:
        with self._connect() as conn:
            profile_count = conn.execute(
                "SELECT COUNT(*) FROM profile"
            ).fetchone()[0]
            proj_count = conn.execute(
                "SELECT COUNT(*) FROM projects"
            ).fetchone()[0]
            task_count = conn.execute(
                "SELECT COUNT(*) FROM tasks"
            ).fetchone()[0]

            if profile_count == 0 and proj_count == 0 and task_count == 0:
                self._write_demo_seed(conn)

    def _write_demo_seed(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT OR REPLACE INTO profile (id, data) VALUES (1, ?)",
            (fde_profile.model_dump_json(),),
        )
        for project in projects:
            conn.execute(
                "INSERT OR REPLACE INTO projects (project_id, data) VALUES (?, ?)",
                (project.project_id, project.model_dump_json()),
            )
        for task in tasks:
            conn.execute(
                "INSERT OR REPLACE INTO tasks (task_id, data) VALUES (?, ?)",
                (task.task_id, task.model_dump_json()),
            )
        conn.commit()

    def reset_to_demo_data(self) -> None:
        """Restore the workspace to the initial synthetic demo scenario."""
        with self._connect() as conn:
            conn.execute("DELETE FROM profile")
            conn.execute("DELETE FROM projects")
            conn.execute("DELETE FROM tasks")
            self._write_demo_seed(conn)

    def load_workspace(self) -> tuple[FDEProfile, list[Project], list[Task]]:
        """Load the current profile, projects, and tasks from SQLite."""
        with self._connect() as conn:
            profile_row = conn.execute(
                "SELECT data FROM profile WHERE id = 1"
            ).fetchone()
            project_rows = conn.execute(
                "SELECT data FROM projects ORDER BY project_id"
            ).fetchall()
            task_rows = conn.execute(
                "SELECT data FROM tasks ORDER BY task_id"
            ).fetchall()

        loaded_profile = (
            FDEProfile.model_validate_json(profile_row[0])
            if profile_row
            else fde_profile
        )
        loaded_projects = [
            Project.model_validate_json(row[0]) for row in project_rows
        ]
        loaded_tasks = [
            Task.model_validate_json(row[0]) for row in task_rows
        ]
        return loaded_profile, loaded_projects, loaded_tasks

    def save_profile(self, profile: FDEProfile) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO profile (id, data) VALUES (1, ?)",
                (profile.model_dump_json(),),
            )
            conn.commit()

    def upsert_project(self, project: Project) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO projects (project_id, data) VALUES (?, ?)",
                (project.project_id, project.model_dump_json()),
            )
            conn.commit()

    def delete_project(self, project_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM projects WHERE project_id = ?",
                (project_id,),
            )
            conn.commit()

    def upsert_task(self, task: Task) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO tasks (task_id, data) VALUES (?, ?)",
                (task.task_id, task.model_dump_json()),
            )
            conn.commit()

    def update_task_status(self, task_id: str, status: TaskStatus) -> None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            if not row:
                return
            task = Task.model_validate_json(row[0])
            updated = task.model_copy(update={"status": status})
            conn.execute(
                "INSERT OR REPLACE INTO tasks (task_id, data) VALUES (?, ?)",
                (task_id, updated.model_dump_json()),
            )
            conn.commit()

    def delete_task(self, task_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM tasks WHERE task_id = ?",
                (task_id,),
            )
            conn.commit()

    def next_task_id(self) -> str:
        _, _, current_tasks = self.load_workspace()
        max_num = 0
        for task in current_tasks:
            if task.task_id.startswith("T") and task.task_id[1:].isdigit():
                max_num = max(max_num, int(task.task_id[1:]))
        return f"T{max_num + 1:03d}"

    def next_project_id(self) -> str:
        _, current_projects, _ = self.load_workspace()
        max_num = 0
        for project in current_projects:
            if project.project_id.startswith("P") and project.project_id[1:].isdigit():
                max_num = max(max_num, int(project.project_id[1:]))
        return f"P{max_num + 1:03d}"

