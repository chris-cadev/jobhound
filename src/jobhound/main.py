import time

import click
import sqlite3
import jobspy
# pyfzf
# notion-client
# schedule

@click.command()
def find():
    '''
    uses jobspy to gather jobs by filters assigned but not limiting the tools itself, this commands is a commodity to use it not a feature. all the jobs will be saved using sqlite
    '''
    pass

@click.command()
def state():
    '''
    changes the state by showing the list of states from notion and save the movement in sqlite
    '''
    pass

@click.command()
def sankey():
    '''
    renders a sankey diagram from the current state movements and state of the job application itself
    '''
    pass

def schedule():
    '''
    starts the schedule to run the find command and save at least 20 job opportunities related to the configured filters
    '''
    while 1:
        schedule.run_pending()
        time.sleep(1)