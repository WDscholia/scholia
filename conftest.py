"""Configuration of pytest, for both the tests and the doctests.

Tests that need an online service are marked with the name of that service,
`@pytest.mark.service('wikidata')`. Doctests cannot be marked, and are listed
in `DOCTEST_SERVICES`. Use `--service` to run only a part of the tests::

    python -m pytest --doctest-modules scholia tests --service offline
    python -m pytest --doctest-modules scholia tests --service wikidata

"""

import socket

import pytest

from scholia.query import set_retries

# The tests query live services, where a rate limit should not fail a test
TEST_RETRIES = 5

# Online services, with the doctests that need them. A test that needs more
# than one service is listed under the most specific one, e.g., a scraped
# website instead of Wikidata. Keep the names in sync with the jobs in
# .github/workflows/main.yml.
DOCTEST_SERVICES = {
    'arxiv': ['scholia.arxiv.get_metadata'],
    'ceur-ws': ['scholia.scrape.ceurws.proceedings_url_to_proceedings'],
    'crossref': ['scholia.doi.get_doi_metadata'],
    'github': ['scholia.github.get_user'],
    'google-scholar': ['scholia.googlescholar.get_user_data'],
    'jmlr': ['scholia.scrape.jmlr.Jmlr.scrape_paper_from_url'],
    'journals.uio.no': ['scholia.scrape.ojs.paper_url_to_q'],
    'neurips': [
        'scholia.scrape.nips.paper_url_to_q',
        'scholia.scrape.nips.scrape_paper_from_url',
    ],
    'qlever': [
        'scholia.query.atomic_number_to_qs',
        'scholia.query.count_authorships',
        'scholia.query.iso639_to_q',
        'scholia.query.q_to_dois',
        'scholia.query.q_to_label',
        'scholia.query.random_author',
        'scholia.query.random_podcast',
        'scholia.query.random_work',
        'scholia.query.website_to_qs',
        'scholia.scrape.ceurws.paper_to_q',
        'scholia.scrape.ceurws.paper_url_to_q',
        'scholia.scrape.nips.paper_to_q',
        'scholia.scrape.ojs.paper_to_q',
        'scholia.scrape.openreview.paper_to_q',
        'scholia.wikipedia.q_to_bibliography_templates',
    ],
    'tidsskrift.dk': ['scholia.scrape.ojs.scrape_paper_from_url'],
    'wikidata': [
        'scholia.query.arxiv_to_qs',
        'scholia.query.atomic_symbol_to_qs',
        'scholia.query.biorxiv_to_qs',
        'scholia.query.cas_to_qs',
        'scholia.query.chemrxiv_to_qs',
        'scholia.query.cordis_to_qs',
        'scholia.query.doi_prefix_to_qs',
        'scholia.query.doi_to_qs',
        'scholia.query.github_to_qs',
        'scholia.query.identifier_to_qs',
        'scholia.query.inchikey_to_qs',
        'scholia.query.issn_to_qs',
        'scholia.query.lipidmaps_to_qs',
        'scholia.query.mesh_to_qs',
        'scholia.query.ncbi_gene_to_qs',
        'scholia.query.ncbi_taxon_to_qs',
        'scholia.query.omim_to_qs',
        'scholia.query.openalex_to_qs',
        'scholia.query.orcid_to_qs',
        'scholia.query.pubchem_to_qs',
        'scholia.query.pubmed_to_qs',
        'scholia.query.ror_to_qs',
        'scholia.query.search_identifier',
        'scholia.query.twitter_to_qs',
        'scholia.query.uniprot_to_qs',
        'scholia.query.viaf_to_qs',
        'scholia.query.wikipathways_to_qs',
    ],
}

LOCAL_HOSTS = {None, 'localhost', '127.0.0.1', '::1'}


def pytest_addoption(parser):
    """Add the option that selects tests by online service."""
    parser.addoption(
        '--service', choices=['offline'] + sorted(DOCTEST_SERVICES),
        help='only run the tests that need this online service, or, with '
             '"offline", those that need none (default: run all tests)')


def pytest_configure(config):
    """Register the marker for tests that need an online service."""
    config.addinivalue_line(
        'markers', 'service(name): the test needs this online service')


def get_service(item):
    """Return the name of the online service of a test, or 'offline'."""
    marker = item.get_closest_marker('service')
    return marker.args[0] if marker else 'offline'


def pytest_collection_modifyitems(config, items):
    """Mark the doctests and select the tests of the requested service."""
    doctests = {name: service for service, names in DOCTEST_SERVICES.items()
                for name in names}
    for item in items:
        if item.name in doctests:
            item.add_marker(pytest.mark.service(doctests[item.name]))
        if get_service(item) not in {'offline', *DOCTEST_SERVICES}:
            raise pytest.UsageError('Unknown service "{}" for {}'.format(
                get_service(item), item.nodeid))

    selected = config.getoption('--service')
    if selected:
        config.hook.pytest_deselected(items=[
            item for item in items if get_service(item) != selected])
        items[:] = [item for item in items if get_service(item) == selected]


@pytest.fixture(autouse=True)
def retries():
    """Set the number of retries before each test.

    This is done for each test, as `create_app` sets it to that of the web app.
    """
    set_retries(TEST_RETRIES)


@pytest.fixture(autouse=True)
def no_unmarked_online_tests(request, monkeypatch):
    """Let a test fail if it goes online without being marked for that."""
    if get_service(request.node) != 'offline':
        return

    getaddrinfo = socket.getaddrinfo

    def local_only(host, *args, **kwargs):
        if host not in LOCAL_HOSTS:
            pytest.fail('This test contacts {}, but is not marked as an '
                        'online test, see conftest.py'.format(host))
        return getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket, 'getaddrinfo', local_only)
