"""Test the API routes for LLM agents and other clients."""

import pytest

from scholia.app import create_app
from scholia.app import views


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
