import click

from jobhound.repositories.sqlite_repo import SQLiteJobRepository
from jobhound.services.notion_sync import sync_from_notion


@click.command()
@click.option("-y", "--yes", is_flag=True, help="Skip confirmation prompt")
def init(yes):
    """
    Initialize/sync database from Notion (Notion is source of truth).
    """
    job_repo = SQLiteJobRepository()
    existing_jobs = job_repo.list(1)

    if existing_jobs and not yes:
        click.confirm(
            f"This will sync from Notion and update {len(existing_jobs)} existing jobs. Continue?",
            abort=True
        )

    sync_from_notion()