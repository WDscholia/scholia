"""Test the number of retries.

The tests need no network, but a local server.

"""

import subprocess
import sys

from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from urllib3 import HTTPResponse

from scholia import api, query
from scholia.config import config

SESSIONS = [query.http_session, api._shared_session]


def retries():
    """Return the number of retries of each shared session."""
    return [session.get_adapter(url).max_retries.total
            for session in SESSIONS for url in ('https://x', 'http://x')]


@pytest.fixture
def server():
    """Run a server that always answers with a rate limit."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.requests_made += 1
            self.send_response(429)
            self.send_header('Content-Length', '0')
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(('127.0.0.1', 0), Handler)
    server.requests_made = 0
    Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def test_tests():
    """Test the number of retries in the tests."""
    assert retries() == [5] * 4


def test_cli():
    """Test the default, in a new process without the pytest fixture."""
    code = ('from scholia import api, query; '
            'print(query.http_session.get_adapter("https://x")'
            '.max_retries.total, '
            'api._shared_session.get_adapter("https://x").max_retries.total)')
    output = subprocess.check_output([sys.executable, '-c', code], text=True)
    expected = config['requests']['cli_retries']
    assert output.split() == [expected] * 2


def test_web():
    """Test that creating the web app sets its number of retries."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    create_app(text_to_topic_q_text_enabled=False)
    assert retries() == [config['requests'].getint('web_retries')] * 4


def test_waits():
    """Test the seconds to wait before each retry, without Retry-After."""
    retry = query.http_session.get_adapter('https://x').max_retries
    waits = []
    for _ in range(3):
        retry = retry.increment('GET', '/', response=HTTPResponse(status=429))
        waits.append(retry.get_backoff_time())
    assert waits == [5, 5, 10]


@pytest.mark.parametrize('session', SESSIONS)
@pytest.mark.parametrize('total', [0, 2])
def test_requests_made(monkeypatch, server, session, total):
    """Test that the number of retries is used, and the 429 returned."""
    monkeypatch.setattr(query.InitialDelayRetry, 'get_backoff_time',
                        lambda self: 0)
    query.set_retries(total)
    url = 'http://127.0.0.1:%d/' % server.server_port
    assert session.get(url).status_code == 429
    assert server.requests_made == total + 1
