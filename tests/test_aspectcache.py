"""Test scholia.aspectcache."""

import logging
import os
import re

import pytest

from scholia import aspectcache
from scholia.aspectcache import (FORMAT, HEADER_SIZE, AspectCache,
                                 AspectLookup, aspect_codes, build_cache,
                                 parse_aspects, write_cache)
from scholia.aspectclasses import ASPECT_CLASSES, classes_to_aspect


MAIN = 'https://main.example/sparql'
SCHOLARLY = 'https://scholarly.example/sparql'

# Items per (endpoint, class) in the fake endpoints.
ITEMS = {
    (MAIN, 'Q5'): [10, 11],                  # human: author
    (MAIN, 'Q571'): [11, 12],                # book: work, lower than author
    (MAIN, 'Q11173'): [13, 14, 15, 16, 17],  # chemical compound
    (SCHOLARLY, 'Q13442814'): [20, 21, 22],  # scholarly article: work
}


@pytest.fixture
def fake_endpoints(monkeypatch):
    """Replace the SPARQL requests by lookups in ITEMS."""
    queries = []

    def stream_items(session, endpoint, query):
        queries.append((endpoint, query))
        classes = re.findall(r'wd:(Q\d+)', query)
        limit = int(re.search(r'LIMIT (\d+)', query).group(1))
        offset = int(re.search(r'OFFSET (\d+)', query).group(1))
        rows = [number for q in classes
                for number in ITEMS.get((endpoint, q), [])]
        return iter(rows[offset:offset + limit])

    monkeypatch.setattr(aspectcache, 'stream_items', stream_items)
    return queries


def test_build_and_read(tmp_path, fake_endpoints):
    """Test priorities, both endpoints and reading back a file."""
    codes, header = build_cache(endpoint=MAIN, scholarly_endpoint=SCHOLARLY,
                                page_size=2, session=object())
    path = str(tmp_path / 'cache.bin')
    write_cache(path, codes, header)

    cache = AspectCache(path)
    assert cache.aspect('Q10') == 'author'
    assert cache.aspect('Q11') == 'author'
    assert cache.aspect('Q12') == 'work'
    assert cache.aspect('Q17') == 'chemical'
    assert cache.aspect('Q21') == 'work'
    assert cache.aspect(22) == 'work'
    assert cache.aspect('Q1') == 'topic'
    assert cache.aspect('Q23') == 'topic'
    assert cache.aspect('Q123456789', default=None) is None
    assert cache.header['rows'] == {
        'author': 2, 'work': 5, 'chemical': 5}

    # The file ends at the last item.
    assert (tmp_path / 'cache.bin').stat().st_size == HEADER_SIZE + 23

    # Five chemicals with page size 2 take three pages, and an empty one.
    chemical_queries = [query for endpoint, query in fake_endpoints
                        if 'wd:Q11173' in query]
    assert len(chemical_queries) == 4


def test_build_some_aspects(tmp_path, fake_endpoints):
    """Test that a restricted cache queries only the chosen aspects."""
    codes, header = build_cache(
        aspects=['work', 'chemical'], endpoint=MAIN,
        scholarly_endpoint=SCHOLARLY, page_size=10, session=object())
    path = str(tmp_path / 'cache.bin')
    write_cache(path, codes, header)

    cache = AspectCache(path)
    assert cache.aspect('Q10') == 'topic'
    assert cache.aspect('Q11') == 'work'
    assert cache.aspect('Q13') == 'chemical'
    assert header['included'] == ['work', 'chemical']
    assert not any('wd:Q5 ' in query for _, query in fake_endpoints)


def test_short_page_does_not_stop_paging(monkeypatch, caplog):
    """Test that paging goes on after a page short of a few rows."""
    pages = {0: [1, 2], 3: [4, 5, 6], 6: [7], 9: []}
    offsets = []

    def stream_items(session, endpoint, query):
        offset = int(re.search(r'OFFSET (\d+)', query).group(1))
        offsets.append(offset)
        return iter(pages[offset])

    monkeypatch.setattr(aspectcache, 'stream_items', stream_items)
    with caplog.at_level(logging.WARNING):
        numbers = list(aspectcache.paged_items(object(), MAIN, ['Q5'], 3))
    assert numbers == [1, 2, 4, 5, 6, 7]
    assert offsets == [0, 3, 6, 9]
    assert 'page from offset 0 had only 2 of 3 rows' in caplog.text
    assert 'offset 6' not in caplog.text


def test_write_replaces_file(tmp_path):
    """Test that an existing cache is replaced and no temporary is left."""
    path = str(tmp_path / 'cache.bin')
    header = {'format': aspectcache.FORMAT, 'aspects': ['author']}
    write_cache(path, bytearray([0, 1]), header)
    write_cache(path, bytearray([0, 0, 1]), header)
    cache = AspectCache(path)
    assert cache.aspect('Q1') == 'topic'
    assert cache.aspect('Q2') == 'author'
    assert [p.name for p in tmp_path.iterdir()] == ['cache.bin']


def test_not_a_cache(tmp_path):
    """Test that another file is refused."""
    path = tmp_path / 'other.bin'
    path.write_bytes(b'{"format": "something else"}'.ljust(HEADER_SIZE))
    with pytest.raises(ValueError):
        AspectCache(str(path))


def test_parse_aspects():
    """Test parsing of the --aspects option."""
    assert parse_aspects(None) is None
    assert parse_aspects('chemical,chemical-class') == [
        'chemical', 'chemical_class']
    with pytest.raises(ValueError):
        parse_aspects('chemical,no-such-aspect')


def test_classes_to_aspect_order():
    """Test that the first matching aspect in ASPECT_CLASSES wins."""
    for index, (aspect, classes) in enumerate(ASPECT_CLASSES):
        earlier = [a for a, _ in ASPECT_CLASSES[:index]]
        if aspect not in earlier:
            assert classes_to_aspect(classes[:1]) == aspect
    assert classes_to_aspect(['Q13442814', 'Q5']) == 'author'
    # Stable isotope, also modelled as a chemical compound
    assert classes_to_aspect(['Q11173', 'Q878130']) == 'isotope'


def write_small_cache(path, codes, aspects=None):
    """Write a cache with the given codes per item number."""
    header = {'format': FORMAT, 'aspects': aspects or aspect_codes(),
              'created': '2026-12-22T00:00:00+00:00'}
    write_cache(str(path), bytearray(codes), header)


def test_lookup_follows_new_file(tmp_path, monkeypatch, caplog):
    """Test a missing file, a new file, and a replaced file."""
    monkeypatch.setattr(aspectcache, 'CHECK_INTERVAL', 0)
    path = tmp_path / 'cache.bin'
    lookup = AspectLookup(str(path))
    author = aspect_codes().index('author') + 1
    work = aspect_codes().index('work') + 1

    with caplog.at_level(logging.WARNING):
        assert lookup.aspect('Q1') == 'topic'
        assert lookup.aspect('Q1') == 'topic'
    assert len(caplog.records) == 1
    assert 'No aspect cache' in caplog.text

    write_small_cache(path, [0, author])
    assert lookup.aspect('Q1') == 'author'

    write_small_cache(path, [0, work])
    os.utime(path, (1, 1))  # a new modification time, also on fast disks
    with caplog.at_level(logging.WARNING):
        assert lookup.aspect('Q1') == 'work'
    assert 'is from 2026-12-22' in caplog.text


def test_lookup_checks_at_most_once_per_interval(tmp_path):
    """Test that a new file is not seen before the interval is over."""
    path = tmp_path / 'cache.bin'
    lookup = AspectLookup(str(path))
    assert lookup.aspect('Q1') == 'topic'
    write_small_cache(path, [0, 1])
    assert lookup.aspect('Q1') == 'topic'


@pytest.fixture
def app(tmp_path):
    """Return the web application with a small aspect cache."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    # All aspects, whatever a scholia.ini in the working directory says
    app = create_app(text_to_topic_q_text_enabled=False,
                     enabled_aspects='all')
    path = tmp_path / 'cache.bin'
    names = aspect_codes()
    write_small_cache(path, [0, names.index('author') + 1,
                             names.index('chemical_class') + 1, 0,
                             len(names) + 1],
                      aspects=names + ['no_such_aspect'])
    app.aspect_lookup = AspectLookup(str(path))
    return app


def test_redirect_q(app):
    """Test that /<q> redirects to the aspect from the cache."""
    client = app.test_client()
    expected = {'Q1': '/author/Q1', 'Q2': '/chemical-class/Q2',
                'Q3': '/topic/Q3', 'Q4': '/topic/Q4', 'Q99': '/topic/Q99'}
    for q, location in expected.items():
        response = client.get('/' + q)
        assert response.status_code == 302
        assert response.headers['Location'] == location


def test_lookup_status(tmp_path):
    """Test the status of a missing and of an existing cache."""
    path = tmp_path / 'cache.bin'
    lookup = AspectLookup(str(path))
    assert lookup.status() == {'path': str(path), 'available': False,
                               'problem': 'missing'}

    lookup = AspectLookup(str(path))
    write_small_cache(path, [0, 1])
    status = lookup.status()
    assert status['available'] and status['problem'] is None
    assert status['created'] == '2026-12-22T00:00:00+00:00'
    assert not status['stale']


def test_backend_shows_aspect_cache(app):
    """Test that /backend reports the aspect cache, as HTML and JSON."""
    client = app.test_client()
    html = client.get('/backend').get_data(as_text=True)
    assert 'Aspect Cache' in html
    assert '2026-12-22T00:00:00+00:00' in html
    data = client.get('/backend',
                      headers={'Accept': 'application/json'}).get_json()
    assert data['aspect_cache']['available']


def test_statistics_shows_aspect_cache(app, tmp_path):
    """Test that /statistics has the rows per aspect, if there is a cache."""
    path = tmp_path / 'statistics.bin'
    header = {'format': aspectcache.FORMAT, 'aspects': aspect_codes(),
              'created': '2026-12-22T00:00:00+00:00',
              'rows': {'podcast_season': 78, 'work': 1234567}}
    aspectcache.write_cache(str(path), b'', header)
    app.aspect_lookup = AspectLookup(str(path))
    client = app.test_client()
    html = client.get('/statistics').get_data(as_text=True)
    assert '<a href="/work/">Work</a>' in html
    assert 'Podcast season' in html
    assert html.index('1,234,567') < html.index('<td>78</td>')
    assert 'cmd=stats' in html

    app.aspect_lookup = AspectLookup(str(tmp_path / 'missing.bin'))
    response = client.get('/statistics')
    assert response.status_code == 200
    assert 'is not available on this server' in response.get_data(as_text=True)


def test_isotope_pages(app):
    """Test the isotope page and its index page."""
    client = app.test_client()
    html = client.get('/isotope/Q840660').get_data(as_text=True)
    for panel in ('data', 'decays-to', 'decays-from', 'isotopes',
                  'recent-literature'):
        assert 'id="' + panel in html
    assert 'Q3658306' in client.get('/isotope/').get_data(as_text=True)


def test_every_aspect_has_a_page(app):
    """Test that each aspect in ASPECT_CLASSES has a show_ endpoint."""
    for aspect in aspect_codes():
        assert 'app.show_' + aspect in app.view_functions
