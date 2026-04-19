import sqlite3
from typing import Optional

from jobhound.core.job import Job
from jobhound.repositories.interfaces import JobRepository


class DatabaseConnectionFactory:
    """Creates database connections"""

    DEFAULT_DB = "app.db"

    @staticmethod
    def create(db_path: str = None) -> sqlite3.Connection:
        """Create a database connection"""
        path = db_path or DatabaseConnectionFactory.DEFAULT_DB
        return sqlite3.connect(path)

    


class SQLiteJobRepository(JobRepository):
    """SQLite implementation of JobRepository"""

    def __init__(self, factory: DatabaseConnectionFactory = None):
        self._factory = factory or DatabaseConnectionFactory()
        self._init_schema()

    def _get_connection(self) -> sqlite3.Connection:
        return self._factory.create()

    def _init_schema(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notion_data (
                    id TEXT PRIMARY KEY,
                    company TEXT,
                    hiring_manager TEXT,
                    location TEXT,
                    job_link TEXT UNIQUE,
                    source TEXT,
                    "frameworks_/_tools" TEXT,
                    "primary_languages" TEXT,
                    "main_lesson" TEXT,
                    "team_size" INTEGER,
                    status TEXT
                )
            """)
            conn.commit()

    def upsert(self, job: Job) -> None:
        import uuid

        frameworks_str = ",".join(job.frameworks)
        languages_str = ",".join(job.languages)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM notion_data WHERE job_link = ?", (job.url,))
            existing = cursor.fetchone()

            if existing:
                cursor.execute("""
                    UPDATE notion_data SET
                        company = ?,
                        hiring_manager = ?,
                        location = ?,
                        source = ?,
                        "frameworks_/_tools" = ?,
                        "primary_languages" = ?,
                        "main_lesson" = ?,
                        "team_size" = ?
                    WHERE job_link = ?
                """, (
                    job.company,
                    job.title,
                    job.location,
                    job.source,
                    frameworks_str,
                    languages_str,
                    job.main_lesson,
                    job.team_size,
                    job.url
                ))
            else:
                new_id = str(uuid.uuid4())
                cursor.execute("""
                    INSERT INTO notion_data (
                        id, company, hiring_manager, location, job_link, source,
                        "frameworks_/_tools", "primary_languages", "main_lesson", "team_size", status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    new_id,
                    job.company,
                    job.title,
                    job.location,
                    job.url,
                    job.source,
                    frameworks_str,
                    languages_str,
                    job.main_lesson,
                    job.team_size,
                    job.status
                ))
            conn.commit()

    def get_by_url(self, url: str) -> Optional[Job]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, company, hiring_manager, location, job_link, source,
                       "frameworks_/_tools", "primary_languages", "main_lesson", "team_size", status
                FROM notion_data WHERE job_link = ?
            """, (url,))
            row = cursor.fetchone()

            if not row:
                return None

            return Job(
                id=row[0],
                company=row[1],
                title=row[2],
                location=row[3],
                url=row[4],
                source=row[5],
                frameworks=row[6].split(",") if row[6] else [],
                languages=row[7].split(",") if row[7] else [],
                main_lesson=row[8] or "",
                team_size=row[9],
                status=row[10] or "New",
            )

    def list(self, limit: int) -> list[Job]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, company, hiring_manager, location, job_link, source,
                       "frameworks_/_tools", "primary_languages", "main_lesson", "team_size", status
                FROM notion_data
                LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()

            jobs = []
            for row in rows:
                jobs.append(Job(
                    id=row[0],
                    company=row[1],
                    title=row[2],
                    location=row[3],
                    url=row[4],
                    source=row[5],
                    frameworks=row[6].split(",") if row[6] else [],
                    languages=row[7].split(",") if row[7] else [],
                    main_lesson=row[8] or "",
                    team_size=row[9],
                    status=row[10] or "New",
                ))
            return jobs

    def update_notion_id(self, url: str, notion_id: str) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE notion_data SET id = ? WHERE job_link = ?',
                (notion_id, url)
            )
            conn.commit()