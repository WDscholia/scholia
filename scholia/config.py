"""config.

Usage:
  scholia.config

"""

import configparser

from io import StringIO

from os.path import exists, expanduser


CONFIG_FILENAMES = [
    'scholia.ini',
    '~/etc/scholia.ini',
    '~/scholia.ini']

DEFAULTS = """
[query-server]
sparql_endpoint = https://qlever.dev/api/wikidata
sparql_editurl = https://wikidata-query-gui.scholia.wiki/#
sparql_embedurl = https://wikidata-query-gui.scholia.wiki/embed.html#
sparql_endpoint_name = View in Wikidata Query GUI
rest_api_endpoint = https://www.wikidata.org/w/rest.php
# QLever statistics (JSON), for the number of triples on /statistics
stats_url = https://qlever.dev/api/wikidata?cmd=stats

[landing-page]
# Examples on the front page: the number of profiles, combinations of items,
# and redirects of identifiers. The aspects take turns, those listed here
# first, then the others. The examples are in scholia/app/examples/.
aspects = author, organization, topic, use, venue, publisher, work
profiles = 6
combinations = 4
redirects = 6

[aspects]
enabled = all

[requests]
# Wikimedia's rate limits are stricter without a full URL or an email address
user_agent = Scholia/0.3 (https://scholia.toolforge.org/)
# Number of retries after a rate limit (HTTP 429) or a temporary server error:
# on the command line, and in the web app, where a visitor is waiting
cli_retries = 3
web_retries = 0

[aspect-cache]
# Aspect of each Wikidata item, built by `scholia refresh-aspect-cache`.
# A relative path is relative to the working directory. The endpoints are
# the main Wikidata graph and the scholarly-article graph.
path = aspect-cache.bin
endpoint = https://query-next.wikidata.org/sparql
scholarly_endpoint = https://query-scholarly-next.wikidata.org/sparql
page_size = 5000000
"""


config = configparser.ConfigParser()

config.read_file(StringIO(DEFAULTS))

for filename in CONFIG_FILENAMES:
    full_filename = expanduser(filename)
    if exists(full_filename):
        config.read(full_filename)
        break


if __name__ == '__main__':
    for section in config.sections():
        print(f"[{section}]")
        for key in config[section]:
            print(f"{key} = {config[section].get(key)}")
        print()
