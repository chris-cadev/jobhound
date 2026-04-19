from abc import ABC, abstractmethod
from typing import Optional

from jobhound.core.job import Job


class JobRepository(ABC):
    @abstractmethod
    def upsert(self, job: Job) -> None:
        """Insert or update a job"""
        pass

    @abstractmethod
    def get_by_url(self, url: str) -> Optional[Job]:
        """Get job by URL"""
        pass

    @abstractmethod
    def list(self, limit: int) -> list[Job]:
        """List jobs with limit"""
        pass

    @abstractmethod
    def update_notion_id(self, url: str, notion_id: str) -> None:
        """Update notion_id for a job by URL"""
        pass


class NotionSyncRepository(ABC):
    @abstractmethod
    def sync_job(self, job: Job) -> str:
        """Sync job to Notion, returns notion page ID"""
        pass

    @abstractmethod
    def sync_jobs(self, jobs: list[Job]) -> list[str]:
        """Sync multiple jobs to Notion in parallel"""
        pass