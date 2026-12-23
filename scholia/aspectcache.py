"""Cache of the Scholia aspect of every Wikidata item.

The cache is one binary file in which byte *n* holds the aspect code of the
Wikidata item with number *n*, e.g. Q42 for n = 42. Code 0 means that no
aspect is known, i.e. 'topic'. Looking up an item is reading one byte, so
the file can be used without any call to Wikidata. It is built from SPARQL
queries and is meant to be refreshed regularly, e.g. once a day.

File format
-----------
The file starts with a header of :data:`HEADER_SIZE` bytes: JSON padded
with spaces. It names the aspect of each code (code *i* is
``aspects[i - 1]``), so readers do not depend on numbers built into the
program. One byte per item follows, so the aspect code of item *n* is at
offset ``HEADER_SIZE + n``. Items beyond the end of the file have code 0.

How the cache is built
----------------------
For each aspect in :data:`scholia.aspectclasses.ASPECT_CLASSES`, a query on
the main Wikidata endpoint lists the items that are an instance of one of
the aspect's classes. Scholarly articles are not in that endpoint: they are
listed from the scholarly endpoint, as 'work'. Large results are fetched in
pages with LIMIT and OFFSET.

When an item matches several aspects, the aspect listed first in
ASPECT_CLASSES wins. The aspects are therefore written in reverse order of
priority, each one overwriting the codes written before it.

The new file is written next to the old one and then renamed, so a reader
never sees a file that is half written. If a query fails, the old file is
kept.

Usage
-----
Build the cache for all aspects, or only for some::

    $ scholia refresh-aspect-cache
    $ scholia refresh-aspect-cache --aspects=chemical,chemical_class

The file path, the endpoints and the page size are set in the
``[aspect-cache]`` section of scholia.ini.

The web application reads the cache through :class:`AspectLookup`, which
picks up a new file by itself.

"""

import datetime
import json
import logging
import mmap
import os
import re
import time

import requests

from .aspectclasses import ASPECT_CLASSES
from .config import config


#: Size in bytes of the JSON header at the start of the cache file.
HEADER_SIZE = 4096

#: Value of 'format' in the header; changed when the format changes.
FORMAT = 'scholia-aspect-cache-1'

#: Class of the items in the scholarly endpoint: scholarly article.
SCHOLARLY_CLASS = 'Q13442814'

#: Aspect of the items in the scholarly endpoint.
SCHOLARLY_ASPECT = 'work'

#: The array of codes grows in steps of this many bytes.
GROW_STEP = 1 << 24

#: Seconds between checks of AspectLookup for a new cache file.
CHECK_INTERVAL = 60

#: Age in seconds from which AspectLookup logs that the cache is old.
STALE_AGE = 2 * 24 * 3600

ITEM_PATTERN = re.compile(rb'/entity/Q(\d+)>')

SPARQL_PREFIXES = (
    'PREFIX wd: <http://www.wikidata.org/entity/>\n'
    'PREFIX wdt: <http://www.wikidata.org/prop/direct/>\n')

RETRY_STATUS = {429, 500, 502, 503, 504}

logger = logging.getLogger(__name__)


def aspect_codes():
    """Return the aspects in the order of their codes.

    Returns
    -------
    aspects : list of str
        Aspect names; the code of ``aspects[i]`` is ``i + 1``.

    Examples
    --------
    >>> aspects = aspect_codes()
    >>> aspects[0]
    'author'
    >>> len(aspects) == len(set(aspects))
    True

    """
    return list(dict.fromkeys(aspect for aspect, _ in ASPECT_CLASSES))


def parse_aspects(value):
    """Parse a comma-separated list of aspects.

    Parameters
    ----------
    value : str or None
        Aspect names as in ASPECT_CLASSES, e.g. 'chemical,chemical_class'.
        Hyphens are read as underscores. None or 'all' means all aspects.

    Returns
    -------
    aspects : list of str or None
        Aspect names, or None for all aspects.

    Raises
    ------
    ValueError
        If an aspect is not in ASPECT_CLASSES.

    Examples
    --------
    >>> parse_aspects('chemical, chemical-class')
    ['chemical', 'chemical_class']
    >>> parse_aspects('all') is None
    True

    """
    if value is None or value.strip().lower() == 'all':
        return None
    known = aspect_codes()
    aspects = []
    for name in value.split(','):
        name = name.strip().lower().replace('-', '_')
        if not name:
            continue
        if name not in known:
            raise ValueError(
                f"Unknown aspect {name!r}; known: {', '.join(known)}")
        aspects.append(name)
    return aspects


def classes_query(classes, limit, offset):
    """Return a query for the items that are an instance of some classes.

    Parameters
    ----------
    classes : list of str
        Wikidata identifiers of the classes.
    limit : int
        Maximum number of rows.
    offset : int
        Number of rows to skip.

    Returns
    -------
    query : str
        SPARQL query with one column, ?item.

    """
    values = ' '.join('wd:' + q for q in classes)
    return SPARQL_PREFIXES + (
        f'SELECT ?item WHERE {{\n'
        f'  VALUES ?class {{ {values} }}\n'
        f'  ?item wdt:P31 ?class .\n'
        f'}}\nLIMIT {limit} OFFSET {offset}\n')


def stream_items(session, endpoint, query, retries=2, retry_wait=30):
    """Run a query and yield the Q numbers of the ?item column.

    The result is read as it arrives, as tab-separated values, so even
    millions of rows need little memory.

    Parameters
    ----------
    session : requests.Session
        HTTP session.
    endpoint : str
        URL of the SPARQL endpoint.
    query : str
        SPARQL query with ?item as first column.
    retries : int
        Number of retries after HTTP 429 or 5xx, or a broken connection.
    retry_wait : int
        Seconds to wait before a retry, unless the server says otherwise.

    Yields
    ------
    number : int
        Number of the item, e.g. 42 for Q42.

    Raises
    ------
    RuntimeError
        If the endpoint does not answer with HTTP 200.

    Notes
    -----
    A retry starts the query again from the first row, so rows may be
    yielded twice. That is harmless here: writing a code twice gives the
    same cache.

    """
    for attempt in range(retries + 1):
        try:
            with session.post(
                    endpoint, data={'query': query}, stream=True,
                    headers={'Accept': 'text/tab-separated-values'},
                    timeout=(10, 300)) as response:
                if response.status_code in RETRY_STATUS and attempt < retries:
                    wait = response.headers.get('Retry-After', '')
                    wait = int(wait) if wait.isdigit() else retry_wait
                    logger.warning('HTTP %d from %s, retry in %d s',
                                   response.status_code, endpoint, wait)
                    time.sleep(wait)
                    continue
                if response.status_code != 200:
                    raise RuntimeError(
                        f'HTTP {response.status_code} from {endpoint}: '
                        f'{response.text[:300]}')
                for line in response.iter_lines():
                    match = ITEM_PATTERN.search(line)
                    if match:
                        yield int(match.group(1))
                return
        except requests.exceptions.RequestException as exception:
            if attempt >= retries:
                raise
            logger.warning('%s from %s, retry in %d s',
                           exception, endpoint, retry_wait)
            time.sleep(retry_wait)


def paged_items(session, endpoint, classes, page_size):
    """Yield the Q numbers of all items of some classes, page by page.

    Parameters
    ----------
    session : requests.Session
        HTTP session.
    endpoint : str
        URL of the SPARQL endpoint.
    classes : list of str
        Wikidata identifiers of the classes.
    page_size : int
        Number of rows per query.

    Yields
    ------
    number : int
        Number of the item, e.g. 42 for Q42.

    Notes
    -----
    The queries have no ORDER BY, which would be slow for millions of
    rows. Paging then relies on the endpoint returning rows in the same
    order for each page, which holds as long as its data does not change
    in between. An update between two pages can make an item be missed;
    the next refresh corrects that.

    Paging stops at the first page without rows, not at the first page
    with fewer rows than `page_size`: an endpoint may return a page short
    of a few rows that is not the last one. Such a page is logged as a
    warning when the next page turns out to have rows.

    """
    offset = 0
    short = None
    while True:
        start = time.monotonic()
        rows = 0
        query = classes_query(classes, page_size, offset)
        for number in stream_items(session, endpoint, query):
            rows += 1
            yield number
        logger.info('%s: %d rows from offset %d in %.1f s',
                    endpoint, rows, offset, time.monotonic() - start)
        if rows == 0:
            return
        if short is not None:
            logger.warning('%s: page from offset %d had only %d of %d rows',
                           endpoint, short[0], short[1], page_size)
        short = (offset, rows) if rows < page_size else None
        offset += page_size


def build_cache(aspects=None, endpoint=None, scholarly_endpoint=None,
                page_size=None, session=None):
    """Query the aspect of all items and return the cache contents.

    Parameters
    ----------
    aspects : list of str or None
        Aspects to include, e.g. ['chemical', 'chemical_class']. None
        includes all aspects. Items of other aspects get code 0.
    endpoint : str or None
        SPARQL endpoint for all items but scholarly articles. Default from
        the configuration.
    scholarly_endpoint : str or None
        SPARQL endpoint with the scholarly articles. Default from the
        configuration.
    page_size : int or None
        Number of rows per query. Default from the configuration.
    session : requests.Session or None
        HTTP session. Default is a new session with Scholia's user agent.

    Returns
    -------
    codes : bytearray
        Aspect code per item number.
    header : dict
        Metadata for the file header.

    """
    cache_config = config['aspect-cache']
    endpoint = endpoint or cache_config.get('endpoint')
    scholarly_endpoint = (scholarly_endpoint
                          or cache_config.get('scholarly_endpoint'))
    page_size = page_size or cache_config.getint('page_size')
    if session is None:
        session = requests.Session()
        session.headers['User-Agent'] = config['requests'].get('user_agent')

    names = aspect_codes()
    included = set(names if aspects is None else aspects)
    codes = bytearray()
    zeros = bytes(GROW_STEP)
    last = 0
    counts = dict.fromkeys(names, 0)
    start = time.monotonic()

    # Lowest priority first, so that higher priorities overwrite.
    for aspect, classes in reversed(ASPECT_CLASSES):
        if aspect not in included:
            continue
        code = names.index(aspect) + 1
        sources = [(endpoint, classes)]
        if aspect == SCHOLARLY_ASPECT and SCHOLARLY_CLASS in classes:
            sources.append((scholarly_endpoint, [SCHOLARLY_CLASS]))
        for source, source_classes in sources:
            for number in paged_items(session, source, source_classes,
                                      page_size):
                while number >= len(codes):
                    codes.extend(zeros)
                codes[number] = code
                counts[aspect] += 1
                last = max(last, number)

    # Drop the unused room after the last item.
    del codes[last + 1:]

    header = {
        'format': FORMAT,
        'created': datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec='seconds'),
        'aspects': names,
        'included': sorted(included, key=names.index),
        'rows': {aspect: n for aspect, n in counts.items() if n},
        'endpoints': [endpoint, scholarly_endpoint],
        'seconds': round(time.monotonic() - start),
    }
    return codes, header


def write_cache(path, codes, header):
    """Write a cache file, replacing an existing one at once.

    Parameters
    ----------
    path : str
        Path of the cache file.
    codes : bytes or bytearray
        Aspect code per item number.
    header : dict
        Metadata, written as JSON at the start of the file.

    Raises
    ------
    ValueError
        If the header does not fit in HEADER_SIZE bytes.

    """
    data = json.dumps(header, indent=1).encode('utf-8')
    if len(data) >= HEADER_SIZE:
        raise ValueError(f'Header of {len(data)} bytes is too large')
    temporary = path + '.tmp'
    with open(temporary, 'wb') as file:
        file.write(data.ljust(HEADER_SIZE - 1) + b'\n')
        file.write(codes)
    os.replace(temporary, path)


def refresh(path=None, aspects=None):
    """Build the cache and write it to a file.

    Parameters
    ----------
    path : str or None
        Path of the cache file. Default from the configuration.
    aspects : list of str or None
        Aspects to include. None includes all aspects.

    Returns
    -------
    header : dict
        Metadata of the new cache.

    """
    path = path or config['aspect-cache'].get('path')
    codes, header = build_cache(aspects=aspects)
    write_cache(path, codes, header)
    logger.info('Wrote %s: %d items, %.1f MB, %d s', path,
                sum(header['rows'].values()),
                (HEADER_SIZE + len(codes)) / 1e6, header['seconds'])
    return header


class AspectCache(object):
    """Read-only access to a cache file.

    Parameters
    ----------
    path : str
        Path of the cache file.

    Raises
    ------
    ValueError
        If the file is not an aspect cache.

    Examples
    --------
    >>> cache = AspectCache('aspects.bin')  # doctest: +SKIP
    >>> cache.aspect('Q5')  # doctest: +SKIP
    'topic'

    """

    def __init__(self, path):
        """Open the file and read its header."""
        self.path = path
        with open(path, 'rb') as file:
            self.header = json.loads(file.read(HEADER_SIZE))
            if self.header.get('format') != FORMAT:
                raise ValueError(f'{path} is not a {FORMAT} file')
            size = os.fstat(file.fileno()).st_size
            self._map = (mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
                         if size > HEADER_SIZE else b'')
        self._aspects = self.header['aspects']

    def code(self, q):
        """Return the aspect code of an item.

        Parameters
        ----------
        q : str or int
            Wikidata item identifier, e.g. 'Q42', or its number.

        Returns
        -------
        code : int
            Aspect code; 0 if no aspect is known.

        """
        number = int(q[1:]) if isinstance(q, str) else int(q)
        offset = HEADER_SIZE + number
        if number < 0 or offset >= len(self._map):
            return 0
        return self._map[offset]

    def aspect(self, q, default='topic'):
        """Return the aspect of an item.

        Parameters
        ----------
        q : str or int
            Wikidata item identifier, e.g. 'Q42', or its number.
        default : str
            Aspect for items without a known aspect.

        Returns
        -------
        aspect : str
            Aspect name as in ASPECT_CLASSES, e.g. 'chemical_class'.

        """
        code = self.code(q)
        if code == 0 or code > len(self._aspects):
            return default
        return self._aspects[code - 1]


class AspectLookup(object):
    """Look up aspects in the cache file, following its updates.

    The file is opened on the first lookup. After that, at most once every
    :data:`CHECK_INTERVAL` seconds, it checks whether the file was replaced
    by a refresh, and if so, opens the new one. Without a usable file,
    every item gets the default aspect. A missing, unreadable or old file
    is logged as a warning, once.

    Parameters
    ----------
    path : str or None
        Path of the cache file. Default from the configuration.

    Examples
    --------
    >>> lookup = AspectLookup('no-such-file.bin')
    >>> lookup.aspect('Q42')
    'topic'

    """

    def __init__(self, path=None):
        """Set up the lookup; the file is opened on first use."""
        self.path = path or config['aspect-cache'].get('path')
        self._cache = None
        self._mtime = None
        self._checked = None
        self._warned = None
        self._problem = None

    def _warn_once(self, key, message, *args):
        if self._warned != key:
            self._warned = key
            logger.warning(message, *args)

    def _update(self):
        now = time.monotonic()
        if self._checked is not None and now - self._checked < CHECK_INTERVAL:
            return
        self._checked = now
        try:
            mtime = os.stat(self.path).st_mtime
        except OSError:
            self._problem = 'missing'
            self._warn_once('missing', 'No aspect cache %s; build it with '
                            '"scholia refresh-aspect-cache"', self.path)
            return
        if mtime != self._mtime:
            try:
                self._cache = AspectCache(self.path)
            except (OSError, ValueError) as exception:
                self._problem = 'unreadable'
                self._warn_once(('unreadable', mtime),
                                'Cannot read aspect cache %s: %s',
                                self.path, exception)
                return
            self._mtime = mtime
        self._problem = None
        if time.time() - mtime > STALE_AGE:
            self._warn_once(('old', mtime), 'Aspect cache %s is from %s',
                            self.path, self._cache.header.get('created'))

    def aspect(self, q, default='topic'):
        """Return the aspect of an item.

        Parameters
        ----------
        q : str or int
            Wikidata item identifier, e.g. 'Q42', or its number.
        default : str
            Aspect for items without a known aspect, and for all items
            while there is no usable cache file.

        Returns
        -------
        aspect : str
            Aspect name as in ASPECT_CLASSES, e.g. 'chemical_class'.

        """
        self._update()
        if self._cache is None:
            return default
        return self._cache.aspect(q, default=default)

    def status(self):
        """Return the state of the cache, e.g. for the /backend page.

        Returns
        -------
        status : dict
            ``path`` of the file, whether a cache is ``available``, and a
            ``problem`` with the file: None, 'missing' or 'unreadable'.
            With a cache also: when it was ``created``, its ``age_hours``,
            whether it is ``stale`` (older than :data:`STALE_AGE`), the
            ``aspects`` included, the ``rows`` per aspect, the ``seconds``
            the refresh took, and the ``endpoints`` it used. While a
            replaced file cannot be read, these describe the cache in use.

        Examples
        --------
        >>> status = AspectLookup('no-such-file.bin').status()
        >>> status['available'], status['problem']
        (False, 'missing')

        """
        self._update()
        status = {'path': self.path, 'available': self._cache is not None,
                  'problem': self._problem}
        if self._cache is None:
            return status
        header = self._cache.header
        age = time.time() - self._mtime
        status.update(
            created=header.get('created'),
            age_hours=round(age / 3600, 1),
            stale=age > STALE_AGE,
            aspects=header.get('included', header.get('aspects', [])),
            rows=header.get('rows', {}),
            seconds=header.get('seconds'),
            endpoints=header.get('endpoints', []))
        return status
