import click

from jobhound.commands.find import find
from jobhound.commands.init import init
from jobhound.commands.list import list_jobs


@click.group()
@click.version_option(version="0.1.0", prog_name="jobhound")
def cli():
    """Job CLI tool"""
    pass


cli.add_command(find)
cli.add_command(init)
cli.add_command(list_jobs)


if __name__ == "__main__":
    cli()