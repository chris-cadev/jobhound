from jobhound.core.job import Job
from jobhound.repositories.interfaces import JobRepository, NotionSyncRepository


def sync_jobs_to_local(
    jobs: list[Job],
    job_repo: JobRepository,
) -> tuple[int, int, int]:
    """
    Sync jobs to local SQLite database.
    Returns (inserted, updated, skipped) counts.
    """
    inserted = 0
    updated = 0
    skipped = 0

    for job in jobs:
        existing = job_repo.get_by_url(job.url)

        if existing:
            job.id = existing.id
            if existing.notion_id:
                job.notion_id = existing.notion_id
            job_repo.upsert(job)
            updated += 1
        else:
            try:
                job_repo.upsert(job)
                inserted += 1
            except Exception as e:
                if "UNIQUE constraint" in str(e):
                    skipped += 1
                else:
                    raise
                continue

    return inserted, updated, skipped


def sync_jobs_to_notion(
    jobs: list[Job],
    job_repo: JobRepository,
    notion_repo: NotionSyncRepository,
) -> list[str]:
    """
    Sync jobs to Notion and update local DB with notion IDs.
    Returns list of notion page IDs.
    """
    notion_page_ids = notion_repo.sync_jobs(jobs)

    for i, job in enumerate(jobs):
        page_id = notion_page_ids[i] if i < len(notion_page_ids) else None
        if page_id and page_id not in ("error", None):
            if isinstance(page_id, dict) and "error" in page_id:
                continue
            job_repo.update_notion_id(job.url, page_id)

    return notion_page_ids


