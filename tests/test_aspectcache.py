"""Test scholia.aspectcache."""

import re

import pytest

from scholia import aspectcache
from scholia.aspectcache import (HEADER_SIZE, AspectCache, build_cache,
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

    # Five chemicals with page size 2 take three pages.
    chemical_queries = [query for endpoint, query in fake_endpoints
                        if 'wd:Q11173' in query]
    assert len(chemical_queries) == 3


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
