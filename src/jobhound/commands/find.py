import sys

import click

from jobhound.services.search import search_jobs
from jobhound.repositories.sqlite_repo import SQLiteJobRepository
from jobhound.repositories.notion_repo import NotionSyncRepositoryImpl
from jobhound.services.sync import sync_jobs_to_local, sync_jobs_to_notion


def parse_extra_args(extra_args):
    kwargs = {}

    for item in extra_args:
        if "=" not in item:
            raise click.BadParameter(f"Invalid format: {item} (use key=value)")

        key, value = item.split("=", 1)

        if value.lower() in ("true", "false"):
            value = value.lower() == "true"
        elif value.isdigit():
            value = int(value)

        kwargs[key] = value

    return kwargs


def echo(msg, verbose=False, quiet=False):
    if not quiet:
        click.echo(msg)
    if verbose:
        click.echo(msg, file=sys.stderr)


@click.command(context_settings=dict(ignore_unknown_options=True))
@click.option("--search", default="software engineer")
@click.option("--location", default="remote")
@click.option("--results", default=50)
@click.option("-v", "--verbose", is_flag=True, help="Enable verbose output")
@click.option("-q", "--quiet", is_flag=True, help="Suppress non-essential output")
@click.argument("extra_args", nargs=-1)
def find(search, location, results, verbose, quiet, extra_args):
    """
    Flexible job search command.

    Example:
    ... find --search "python" hours_old=24 linkedin_fetch_description=true
    """

    base_kwargs = {
        "search_term": search,
        "location": location,
        "results_wanted": results,
    }

    extra_kwargs = parse_extra_args(extra_args)

    protected = {"search_term", "location"}
    for key in protected:
        if key in extra_kwargs:
            echo(f"Ignoring override of protected param: {key}", verbose, quiet)
            extra_kwargs.pop(key)

    kwargs = {**base_kwargs, **extra_kwargs}

    echo(f"Running with params: {kwargs}", verbose, quiet)

    echo("Searching for jobs...", verbose, quiet)
    with click.progressbar(length=100, label="Searching") as bar:
        jobs = search_jobs(**kwargs)
        bar.update(100)

    if not jobs:
        echo("No jobs found.", verbose, quiet)
        return

    echo(f"Found {len(jobs)} jobs", verbose, quiet)

    job_repo = SQLiteJobRepository()
    notion_repo = NotionSyncRepositoryImpl()

    inserted, updated, skipped = sync_jobs_to_local(jobs, job_repo)

    echo(f"Local sync: Inserted: {inserted}, Updated: {updated}, Skipped: {skipped}", verbose, quiet)

    echo("Syncing to Notion...", verbose, quiet)
    notion_page_ids = sync_jobs_to_notion(jobs, job_repo, notion_repo)

    success_count = sum(1 for pid in notion_page_ids if pid and pid != "error" and not isinstance(pid, dict))
    error_count = len([pid for pid in notion_page_ids if pid == "error" or (isinstance(pid, dict) and "error" in pid)])

    echo(f"Notion sync complete: Success: {success_count}, Errors: {error_count}", verbose, quiet)