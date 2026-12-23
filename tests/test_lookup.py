"""Test looking up identifiers with the Wikidata search.

The tests need no network.

"""

import pytest
import requests

from scholia import query
from scholia.query import (QueryServiceError, arxiv_to_qs, doi_to_qs,
                           github_to_qs, query_to_bindings, search_identifier)

FOUND = {'pages': [{'id': 28923892, 'key': 'Q27061849'}]}
LIMIT = {'exception': 'Please retry in 1169s', 'status': 'ERROR'}


class FakeSession(object):
    """Session that gives the same answer to each request."""

    def __init__(self, answer):
        """Set the answer: (status, JSON), or an exception."""
        self.answer = answer
        self.searches = []

    def get(self, url, params=None, **kwargs):
        """Return the answer."""
        self.searches.append(params.get('q') or params['query'])
        if isinstance(self.answer, Exception):
            raise self.answer
        response = requests.Response()
        response.status_code = self.answer[0]
        response.json = lambda: self.answer[1]
        response._content = str(self.answer[1]).encode()
        return response


@pytest.fixture
def answer(monkeypatch):
    """Return a function that sets the answer to all requests."""
    def set_answer(value):
        session = FakeSession(value)
        monkeypatch.setattr(query, 'lookup_session', session)
        monkeypatch.setattr(query, 'http_session', session)
        monkeypatch.setattr(query, 'SEARCH_RETRY_WAIT', 0)
        return session

    return set_answer


def test_search(answer):
    """Test the search text, with quotes in the value escaped."""
    session = answer((200, FOUND))
    assert github_to_qs('vedina') == ['Q27061849']
    assert search_identifier('P1', 'a"b') == ['Q27061849']
    assert session.searches == ['haswbstatement:"P2037=vedina"',
                                'haswbstatement:"P1=a\\"b"']


def test_no_match(answer):
    """Test an identifier without an item."""
    answer((200, {'pages': []}))
    assert github_to_qs('nobody') == []


@pytest.mark.parametrize('identifier', ['a|P31=Q5', 'vedi*'])
def test_no_search_operators(answer, identifier):
    """Test that a value cannot widen the search: SPARQL is used instead."""
    session = answer((200, {'results': {'bindings': [
        {'item': {'value': 'http://www.wikidata.org/entity/Q27061849'}}]}}))
    assert github_to_qs(identifier) == ['Q27061849']
    assert f'wdt:P2037 "{identifier}"' in session.searches[0]


@pytest.mark.parametrize('error', [
    (429, None), (200, {'error': 'x'}), (502, None),
    requests.exceptions.ConnectTimeout('slow')])
def test_search_error(answer, error):
    """Test that an error is not reported as 'no match'."""
    answer(error)
    with pytest.raises(QueryServiceError):
        github_to_qs('vedina')
    with pytest.raises(QueryServiceError):
        doi_to_qs('10.1/x')
    # Still the documented behavior of identifier_to_qs
    assert arxiv_to_qs('1507.04180') == []


@pytest.mark.parametrize('status, requests_made', [(500, 2), (429, 1)])
def test_retry(answer, status, requests_made):
    """Test that a server error is retried once, and a rate limit is not."""
    session = answer((status, None))
    with pytest.raises(QueryServiceError):
        github_to_qs('vedina')
    assert len(session.searches) == requests_made


def test_query_to_bindings_error(answer):
    """Test that SPARQL queries give a clear error."""
    answer((429, LIMIT))
    with pytest.raises(QueryServiceError, match='HTTP 429.*retry in 1169s'):
        query_to_bindings('')


@pytest.mark.parametrize('path', [
    '/github/vedina', '/orcid/0000-0001-7542-0286', '/ror/02jz4aj89',
    '/atomic-number/6', '/author/random'])
def test_page_on_error(answer, path):
    """Test that the redirect pages answer with 503 instead of 500."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    app = create_app(text_to_topic_q_text_enabled=False)
    answer((429, LIMIT))
    response = app.test_client().get(path)
    assert response.status_code == 503
    assert 'try again later' in response.get_data(as_text=True)


@pytest.mark.parametrize('path', [
    '/doi/10.1/x', '/doi/10.1/x|y', '/id-to-quickstatements?query=10.1234/xyz'
])
@pytest.mark.parametrize('error', [
    (429, LIMIT), (500, None), requests.exceptions.ReadTimeout('slow')])
def test_no_quickstatements_on_error(answer, path, error):
    """Test that no item creation is offered if the DOI was not checked."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    app = create_app(text_to_topic_q_text_enabled=False)
    answer(error)
    response = app.test_client().get(path)
    assert response.status_code == 503
    html = response.get_data(as_text=True)
    assert 'try again later' in html
    assert 'id="qs"' not in html
    assert 'quickstatements.toolforge.org' not in html


def test_quickstatements_if_not_found(answer):
    """Test that item creation is offered if there is no item."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    app = create_app(text_to_topic_q_text_enabled=False)
    answer((200, {'pages': []}))
    html = app.test_client().get('/doi/10.1/x').get_data(as_text=True)
    assert 'id="qs"' in html
