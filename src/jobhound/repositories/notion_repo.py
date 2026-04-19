import os
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from notion_client import Client
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from jobhound.core.job import Job
from jobhound.core.helpers import get_source_from_url
from jobhound.repositories.interfaces import NotionSyncRepository


notion_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(lambda e: True),
    reraise=True
)


class NotionClientFactory:
    """Creates Notion client"""

    @staticmethod
    def create() -> Client:
        api_key = os.getenv("NOTION_API_KEY")
        if not api_key:
            raise ValueError("Missing NOTION_API_KEY in environment")
        return Client(auth=api_key)

    @staticmethod
    def get_database_id() -> str:
        db_id = os.getenv("NOTION_DB_ID")
        if not db_id:
            raise ValueError("Missing NOTION_DB_ID in environment")
        return db_id


class NotionSyncRepositoryImpl(NotionSyncRepository):
    """Notion API implementation of NotionSyncRepository"""

    def __init__(
        self,
        client_factory: NotionClientFactory = None,
        db_id: str = None
    ):
        self._client_factory = client_factory or NotionClientFactory()
        self._db_id = db_id

    @property
    def _notion(self) -> Client:
        return self._client_factory.create()

    @property
    def _database_id(self) -> str:
        if self._db_id:
            return self._db_id
        return self._client_factory.get_database_id()

    @notion_retry
    def _create_or_update_page(self, job: Job) -> str:
        props = {
            "Company": {"title": [{"text": {"content": job.company or "Unknown Company"}}]},
            "Location": {"rich_text": [{"text": {"content": job.location or ""}}]},
            "Job Link": {"url": job.url or ""},
            "Hiring Manager": {"rich_text": [{"text": {"content": job.title or ""}}]},
            "Source": {"select": {"name": job.source}},
        }

        if job.frameworks:
            props["Frameworks / Tools"] = {"multi_select": [{"name": f} for f in job.frameworks[:10]]}

        if job.languages:
            props["Primary Languages"] = {"multi_select": [{"name": l} for l in job.languages[:5]]}

        if job.main_lesson:
            props["Main Lesson"] = {"rich_text": [{"text": {"content": job.main_lesson[:1000]}}]}

        if job.team_size:
            props["Team Size"] = {"number": job.team_size}

        if job.notion_id:
            try:
                self._notion.pages.update(page_id=job.notion_id, properties=props)
                return job.notion_id
            except Exception as e:
                if "Could not find page" in str(e):
                    pass
                else:
                    raise

        result = self._notion.pages.create(
            parent={"type": "database_id", "database_id": self._database_id},
            properties=props
        )
        return result.get("id")

    def sync_job(self, job: Job) -> str:
        if not job.source:
            job.source = get_source_from_url(job.url)
        return self._create_or_update_page(job)

    def sync_jobs(self, jobs: list[Job]) -> list[str]:
        if not jobs:
            return []

        results = []
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [
                executor.submit(self.sync_job, job)
                for job in jobs
            ]
            for f in futures:
                try:
                    results.append(f.result())
                except Exception as e:
                    results.append({"error": str(e)})

        return results