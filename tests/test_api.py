"""Test the API routes for LLM agents and other clients."""

import pytest

from scholia.app import create_app
from scholia.app import views
from scholia.config import config


@pytest.fixture
def client():
    """Return a test client of the app."""
    app = create_app(text_to_topic_q_text_enabled=False)
    app.config['TESTING'] = True
    return app.test_client()


def test_api_aspect(client, monkeypatch):
    """An item of a known class gets its aspect, cacheable for a day."""
    monkeypatch.setattr(views, 'wb_get_rest_entity',
                        lambda q, timeout=None: {})
    monkeypatch.setattr(views, 'rest_entity_to_classes',
                        lambda entity: ['Q5'])
    response = client.get('/api/aspect/Q80')
    assert response.status_code == 200
    assert response.get_json() == {
        'qid': 'Q80', 'aspect': 'author', 'page': '/author/Q80',
        'found': True}
    assert response.cache_control.max_age == 86400


def test_api_aspect_fallback(client, monkeypatch):
    """An item that cannot be fetched gets topic, not cacheable."""
    def fail(q, timeout=None):
        raise ConnectionError('no network')
    monkeypatch.setattr(views, 'wb_get_rest_entity', fail)
    response = client.get('/api/aspect/Q80')
    assert response.status_code == 200
    assert response.get_json() == {
        'qid': 'Q80', 'aspect': 'topic', 'page': '/topic/Q80',
        'found': False}
    assert response.cache_control.max_age is None


def test_api_aspect_invalid_qid(client):
    """Anything but a QID is not found."""
    assert client.get('/api/aspect/P31').status_code == 404
    assert client.get('/api/aspect/Q0').status_code == 404


def test_api_sparql_panels(client):
    """The panels of an aspect come in page order, with their details."""
    response = client.get('/api/sparql/chemical')
    assert response.status_code == 200
    assert response.cache_control.max_age == 86400
    data = response.get_json()
    assert data['aspect'] == 'chemical'
    assert data['query'] == '/api/sparql/chemical/<qid>/<panel>'
    panels = {panel['panel']: panel for panel in data['panels']}
    names = [panel['panel'] for panel in data['panels']]
    assert names.index('structural-identifiers') < names.index('identifiers')
    identifiers = panels['identifiers']
    assert identifiers['method'] == 'POST'
    assert identifiers['kind'] == 'table'
    assert identifiers['endpoint'] == config['query-server'].get(
        'sparql_endpoint')
    assert identifiers['title'] == 'identifiers for this chemical'
    assert identifiers['ask'] is None
    assert identifiers['heading'] == 'Identifiers'
    assert identifiers['variables'] == ['q']
    assert panels['publications-per-year']['kind'] == 'chart'


def test_api_sparql_panels_ask(client):
    """Panels inside an ASK block name the ASK query."""
    data = client.get('/api/sparql/work').get_json()
    panels = {panel['panel']: panel for panel in data['panels']}
    assert panels['cito-incoming']['ask'] == 'ask_work_cito.sparql'
    assert panels['associated-images']['ask'] == 'ask_work_gallery.sparql'


def test_api_sparql_panels_endpoint(client):
    """A #sparql_endpoint comment in the query names the endpoint."""
    data = client.get('/api/sparql/retraction').get_json()
    panels = {panel['panel']: panel for panel in data['panels']}
    assert panels['cito-incoming-chart']['endpoint'] == \
        'https://query-scholarly.wikidata.org/sparql'


def test_api_sparql_panels_variables(client):
    """Queries that need more than q say which variables."""
    data = client.get('/api/sparql/country-topic').get_json()
    assert any('q1' in panel['variables'] for panel in data['panels'])


def test_api_sparql_panels_index(client):
    """Panels of an index page need no QID."""
    data = client.get('/api/sparql/chemical-index').get_json()
    assert all('q' not in panel['variables'] for panel in data['panels'])


def test_api_sparql_panels_unknown(client):
    """An unknown aspect, or a page without panels, gives a 404."""
    assert client.get('/api/sparql/no-such-aspect').status_code == 404
    assert client.get('/api/sparql/Work').status_code == 404


def test_api_sparql_tool_comment(client):
    """A query from the API starts with the scholia-api tool comment."""
    response = client.get('/api/sparql/chemical/Q2270/identifiers')
    assert response.status_code == 200
    assert response.mimetype == 'application/sparql-query'
    query = response.get_data(as_text=True)
    assert query.startswith('# tool: scholia-api\n')
    assert 'wd:Q2270' in query or 'entity/Q2270' in query


def test_page_links_to_api(client):
    """An aspect page links its panel queries, for clients without JS."""
    html = client.get('/chemical/Q2270').get_data(as_text=True)
    assert ('<link rel="alternate" type="application/json" '
            'title="SPARQL panels of this page" '
            'href="/api/sparql/chemical">') in html
    assert 'href="/api/sparql/chemical/Q2270/identifiers"' in html
    assert '<noscript>' in html
    assert ('<li><a href="/api/sparql/chemical/Q2270/identifiers">'
            'Identifiers</a></li>') in html


def test_page_without_panels_has_no_api_links(client):
    """A page without SPARQL panels does not link to the API."""
    html = client.get('/about').get_data(as_text=True)
    assert '/api/sparql/' not in html
