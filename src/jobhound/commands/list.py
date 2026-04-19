import click

from jobhound.repositories.sqlite_repo import SQLiteJobRepository


@click.command()
@click.option("--limit", default=20)
def list_jobs(limit):
    """
    List jobs in local database.
    """
    job_repo = SQLiteJobRepository()
    jobs = job_repo.list(limit)

    click.echo(f"{'STATUS':<8} {'COMPANY':<30} {'URL':<40}")
    click.echo(f"{'-'*8} {'-'*30} {'-'*40}")

    for job in jobs:
        click.echo(f"{job.status:<8} {job.company[:30]:<30} {job.url[:40]}")