"""api.

Usage:
  scholia.api get <qs>...
  scholia.api q-to-classes <q>
  scholia.api q-to-name <q>
  scholia.api search [options] <query>

Options:
  --limit=<limit>  Number of search results to return [default: 10]

Description:
  Interface to the Wikidata API and its bibliographic data.

Examples
--------
  $ python -m scholia.api get Q26857876 Q21172284 | wc
      2    1289   16174

  $ python -m scholia.api q-to-classes Q28133147
  Q13442814

"""

import random

import time

from typing import Optional

import requests
from requests.adapters import HTTPAdapter

from .config import config
from .query import InitialDelayRetry


USER_AGENT = config['requests'].get('user_agent')

HEADERS = {'User-Agent': USER_AGENT}

# Shared session for connection pooling.
# Without this, every requests.get() opens a new TCP/SSL connection,
# which exhausts file descriptors under load (OSError: [Errno 24]).
_shared_session = requests.Session()
_shared_session.headers.update(HEADERS)
_retry = InitialDelayRetry(
    total=5, backoff_factor=2.5, status_forcelist=(429, 502, 503, 504),
    allowed_methods=frozenset(['GET', 'POST']),
    respect_retry_after_header=True, raise_on_status=False,
    initial_delay=5)
_adapter = HTTPAdapter(max_retries=_retry, pool_connections=10,
                       pool_maxsize=20, pool_block=True)
_shared_session.mount('https://', _adapter)
_shared_session.mount('http://', _adapter)

# Must be indexed from zero
MONTH_NUMBER_TO_MONTH = {
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July',
           'August', 'September', 'October', 'November', 'December']
}


def rest_entity_to_smiles(entity):
    """Extract SMILES of a chemical.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    smiles : str
        SMILES as string.

    Examples
    --------
    >>> entity = wb_get_rest_entity('Q48791494')  # doctest: +SKIP
    >>> smiles = rest_entity_to_smiles(entity)  # doctest: +SKIP
    >>> smiles == 'CC(C)[C@H]1CC[C@@]2(CO2)[C@@H]3[C@@H]1C=C(COC3=O)C(=O)O'  # doctest: +SKIP  # noqa: E501
    True

    """
    for statement in entity['statements'].get('P2017', []):
        smiles = statement['value']['content']
        return smiles

    for statement in entity['statements'].get('P233', []):
        smiles = statement['value']['content']
        return smiles

    for statement in entity['statements'].get('P10718', []):
        smiles = statement['value']['content']
        return smiles

    return ''


def is_human(entity):
    """Return true if entity is a human.

    Parameters
    ----------
    entity : dict
        Structure with Wikidata entity.

    Returns
    -------
    result : bool
        Result of comparison.

    """
    classes = entity_to_classes(entity)
    return 'Q5' in classes


def select_value_by_language_preferences(
        choices, preferences=('en', 'de', 'fr')):
    """Select value based on language preference.

    Parameters
    ----------
    choices : dict
        Dictionary with language as keys and strings as values.
    preferences : list or tuple
        Iterator

    Returns
    -------
    value : str
        Selected string. Returns an empty string if there is no choices.

    Examples
    --------
    >>> choices = {'da': 'Bog', 'en': 'Book', 'de': 'Buch'}
    >>> select_value_by_language_preferences(choices)
    'Book'

    """
    if not choices:
        return ''
    for preference in preferences:
        if preference in choices:
            return choices[preference]

    # Select a random one
    # iter here is for Python2
    return next(iter(choices.values()))


def wb_get_rest_entity(
    qs,
    timeout: int = 5,
    session: Optional[requests.Session] = None,
):
    """Get single entity from Wikidata using REST API.

    Parameters
    ----------
    qs : str
        Wikidata entity IDs (e.g., "Q42", "Q1", ...).
    timeout : int, optional
        Per-request timeout in seconds.
    session : requests.Session or None, optional
        Reuse a session (recommended for many batches). If None, uses requests
        directly.

    Returns
    -------
    dict
        Mapping from entity ID to entity data as returned by Wikidata.

    Notes
    -----
    - Uses REST API and thus returns different data.

    Examples
    --------
    >>> out = wb_get_rest_entity("Q42")  # doctest: +SKIP
    >>> isinstance(out, dict)  # doctest: +SKIP
    True

    """
    if not qs:
        return {}

    url = (config['query-server'].get('rest_api_endpoint')
           + "/wikibase/v1/entities/items/")

    # Create/choose a session
    sess = session or _shared_session

    try:
        resp = sess.get(url + qs, headers=HEADERS, timeout=timeout)
        if resp.status_code == 200:
            return resp.json()
        else:
            raise RuntimeError(f"HTTP {resp.status_code} from Wikidata")
    except Exception:
        raise RuntimeError("Network error from Wikidata")


def wb_get_entities(
    qs,
    *,
    batch_size: int = 50,
    rate_limit: float = 2.0,
    max_retries: int = 0,
    timeout: int = 5,
    session: Optional[requests.Session] = None,
    **extra_params,
):
    """Get entities from Wikidata with batching, rate limiting and backoff.

    Parameters
    ----------
    qs : list of str
        Wikidata entity IDs (e.g., ["Q42", "Q1", ...]).
    batch_size : int, optional
        Max IDs per API call (Wikidata limit is 50 for wbgetentities).
    rate_limit : float, optional
        Max requests per second (default 2.0 rps). Use lower if you plan many
        calls.
    max_retries : int, optional
        Max retry attempts per batch for transient errors.
    timeout : int, optional
        Per-request timeout in seconds.
    session : requests.Session or None, optional
        Reuse a session (recommended for many batches). If None, uses requests
        directly.
    **extra_params
        Extra query parameters for wbgetentities
        (e.g., props="labels|descriptions", languages="en|da").

    Returns
    -------
    dict
        Mapping from entity ID to entity data as returned by Wikidata.

    Notes
    -----
    - Implements exponential backoff with jitter on transient errors:
      HTTP 429/5xx, MediaWiki 'maxlag' or 'ratelimited' API errors, or internal
      errors.
    - Respects 'Retry-After' header when present.
    - Sets MediaWiki 'maxlag' to be a good citizen.

    Examples
    --------
    >>> out = wb_get_entities(["Q42", "Q1"], props="labels", languages="en")  # doctest: +SKIP  # noqa: E501
    >>> isinstance(out, dict)  # doctest: +SKIP
    True
    """
    if not qs:
        return {}

    # Deduplicate while keeping order
    # (important if the caller expects same keys back)
    seen = set()
    qs = [q for q in qs if not (q in seen or seen.add(q))]

    url = "https://www.wikidata.org/w/api.php"
    all_entities: dict = {}

    # Simple token bucket: ensure at most `rate_limit` requests per second
    min_interval = 1.0 / rate_limit if rate_limit > 0 else 0.0
    next_allowed_time = 0.0

    # Create/choose a session
    sess = session or _shared_session

    def _sleep_until_allowed():
        nonlocal next_allowed_time
        now = time.monotonic()
        if now < next_allowed_time:
            time.sleep(next_allowed_time - now)
        next_allowed_time = time.monotonic() + min_interval

    def _backoff_sleep(attempt: int, retry_after: Optional[float] = None):
        # Respect Retry-After when present, otherwise
        # exponential backoff + jitter
        if retry_after is not None:
            time.sleep(retry_after)
            return
        base = 0.75  # gentle starting point
        delay = base * (2 ** attempt) + random.uniform(0.0, 0.4)
        time.sleep(delay)

    def _request_batch(batch_ids: list[str]) -> dict:
        ids = "|".join(batch_ids)
        params = {
            "action": "wbgetentities",
            "format": "json",
            "ids": ids,
            "maxlag": 15,  # be polite with Wikidata replicas
        }
        # Allow caller to pass props, languages, normalize, redirects, etc.
        params.update(extra_params)

        for attempt in range(max_retries + 1):
            _sleep_until_allowed()
            try:
                resp = sess.get(url, headers=HEADERS, params=params,
                                timeout=timeout)
            except requests.RequestException as e:
                # Network issue; retry unless out of attempts
                if attempt >= max_retries:
                    msg = f"Network error talking to Wikidata: {e}"
                    raise RuntimeError(msg) from e
                _backoff_sleep(attempt)
                continue

            # Handle HTTP layer
            if resp.status_code == 200:
                data = resp.json()
                # MediaWiki may return API-level errors inside 200 OK
                if "entities" in data:
                    return data["entities"]

                if "error" in data:
                    code = data["error"].get("code", "")
                    info = data["error"].get("info", "")
                    # Transient, retryable API errors
                    if (code in {"maxlag", "ratelimited"}
                            or code.startswith("internal_api_error")):
                        if attempt >= max_retries:
                            msg = (f"Wikidata API error after retries: "
                                   f"{code}: {info}")
                            raise RuntimeError(msg)
                        _backoff_sleep(attempt)
                        continue

                    # Non-retryable API errors
                    err_id = data["error"].get("id", "")
                    raise RuntimeError(
                        f"Wikidata API error: {code}: {info}, id={err_id}")

                # Unexpected 200 without entities or error
                if attempt >= max_retries:
                    raise RuntimeError(("Wikidata API: unexpected response "
                                        "without 'entities' or 'error'."))
                _backoff_sleep(attempt)
                continue

            # Retryable HTTP statuses
            if resp.status_code in (429, 500, 502, 503, 504):
                retry_after_hdr = resp.headers.get("Retry-After")
                retry_after = None
                if retry_after_hdr:
                    try:
                        retry_after = float(retry_after_hdr)
                    except ValueError:
                        retry_after = None

                if attempt >= max_retries:
                    msg = (f"HTTP {resp.status_code} from "
                           "Wikidata after retries.")
                    raise RuntimeError(msg)
                _backoff_sleep(attempt, retry_after=retry_after)
                continue

            # Other HTTP errors: don't retry
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text[:500]
                raise RuntimeError(
                    f"HTTP {resp.status_code} from Wikidata: {detail}")

        # Should not reach here
        raise RuntimeError("Exhausted retries without a result.")

    # Process in batches
    for i in range(0, len(qs), batch_size):
        batch = qs[i:i + batch_size]
        entities = _request_batch(batch)
        all_entities.update(entities)

    return all_entities


def entity_to_authors(entity, return_humanness=False):
    """Extract authors from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item
    return_humanness : bool
        Toogle whether return argument should contain a list of strings or a
        list of tuples with both name and an indication of whether the author
        is a human. Some authors are organizations and formatting of authors
        may need to distinguish between humans and organizations.

    Returns
    -------
    authors : list of str or list of two-tuple
        List with each element representing an author. Each element may either
        be a string with the author name or a tuple with the author name and
        a boolean indicating humanness of the author.

    """
    def statement_to_order(statement):
        LARGE = 10000000
        if 'P1545' in statement.get('qualifiers', []):
            for qualifier in statement['qualifiers']['P1545']:
                # The data value is a string type
                # TODO: handle exceptions?
                return int(qualifier['datavalue']['value'])
        else:
            return LARGE

    qs = []
    orders = []
    claims = entity['claims']
    if 'P50' in claims:
        for statement in claims['P50']:
            qs.append(statement['mainsnak']['datavalue']['value']['id'])
            orders.append(statement_to_order(statement))
    entities = wb_get_entities(qs)

    authornames = []
    if 'P2093' in claims:
        for statement in claims['P2093']:
            value = statement['mainsnak']['datavalue']['value']
            authornames.append((statement_to_order(statement), value, True))

    authors = []
    for order, q in zip(orders, qs):
        label = entity_to_label(entities[q])
        authors.append((order, label, is_human(entities[q])))

    authors.extend(authornames)

    authors.sort()

    if return_humanness:
        return [(author, humanness) for _, author, humanness in authors]
    else:
        return [author for _, author, _ in authors]


def entity_to_classes(entity):
    """Extract 'instance_of' classes.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    classes : list of str
        List of strings.

    Examples
    --------
    >>> entities = wb_get_entities(['Q28133147'])  # doctest: +SKIP
    >>> classes = entity_to_classes(list(entities.values())[0])  # doctest: +SKIP  # noqa: E501
    >>> 'Q13442814' in classes  # doctest: +SKIP
    True

    """
    classes = []
    for statement in entity['claims'].get('P31', []):
        classes.append(statement['mainsnak']['datavalue']['value']['id'])
    return classes


def rest_entity_to_classes(entity):
    """Extract 'instance_of' classes.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata REST API item

    Returns
    -------
    classes : list of str
        List of strings.

    Examples
    --------
    >>> entity = wb_get_rest_entity('Q28133147')  # doctest: +SKIP
    >>> classes = rest_entity_to_classes(entity)  # doctest: +SKIP
    >>> 'Q13442814' in classes  # doctest: +SKIP
    True

    """
    classes = []
    for statement in entity['statements'].get('P31', []):
        classes.append(statement['value']['content'])
    return classes


def entity_to_doi(entity):
    """Extract DOI of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    doi : str
        DOI as string. An empty string is returned if the field is not set.

    Examples
    --------
    >>> entities = wb_get_entities(['Q24239902'])  # doctest: +SKIP
    >>> doi = entity_to_doi(entities['Q24239902'])  # doctest: +SKIP
    >>> doi == '10.1038/438900A'  # doctest: +SKIP
    True

    """
    for statement in entity['claims'].get('P356', []):
        doi = statement['mainsnak']['datavalue']['value']
        return doi

    return ''


def entity_to_full_text_url(entity):
    """Extract full text URL of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    url : str
        URL as string. An empty string is returned if the field is not set.

    Examples
    --------
    >>> entities = wb_get_entities(['Q28374293'])  # doctest: +SKIP
    >>> url = entity_to_full_text_url(entities['Q28374293'])  # doctest: +SKIP
    >>> url == ('http://papers.nips.cc/paper/'
    ...         '5872-efficient-and-robust-automated-machine-learning.pdf')  # doctest: +SKIP  # noqa: E501
    True

    """
    for statement in entity['claims'].get('P953', []):
        url = statement['mainsnak']['datavalue']['value']
        return url

    return ''


def entity_to_journal_title(entity):
    """Extract journal of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    journal : str
        Journal as string. An empty string is returned if the field is not set.

    Examples
    --------
    >>> entities = wb_get_entities(['Q24239902'])  # doctest: +SKIP
    >>> journal = entity_to_journal_title(entities['Q24239902'])  # doctest: +SKIP  # noqa: E501
    >>> journal == 'Nature'  # doctest: +SKIP
    True

    """
    for statement in entity['claims'].get('P1433', []):
        journal_item = statement['mainsnak']['datavalue']['value']['id']
        journal_entities = wb_get_entities([journal_item])
        claims = journal_entities[journal_item]['claims']
        titles = {}
        for journal_statement in claims.get('P1476', []):
            value = journal_statement['mainsnak']['datavalue']['value']
            titles[value['language']] = value['text']
        return select_value_by_language_preferences(titles)

    return ''


def entity_to_label(entity):
    """Extract label from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    label : str
        String with label.

    """
    for language in ['en', 'de', 'da', 'fr', 'es']:
        if language in entity['labels']:
            return entity['labels'][language]['value']
    return ''


def entity_to_month(entity, language='en'):
    """Extract month of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item.
    language : str
        Language, if none, returns the month as a string with the month number.

    Returns
    -------
    month : str or None
        Month as string. If month is not specified, i.e., the precision is year
        then `None` is return.

    """
    for statement in entity['claims'].get('P577', []):
        date = statement['mainsnak']['datavalue']['value']['time']
        month = date[6:8]
        if language is None:
            return month
        elif month == '00':
            return None
        elif language == 'en':
            return MONTH_NUMBER_TO_MONTH['en'][int(month) - 1]
        else:
            raise ValueError('language "{}" not support'.format(language))
    return None


def rest_entity_to_name(entity, languages=None):
    """Extract the name of the item.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata REST API item representing a person.

    languages : list[str]
        List of language code strings

    Returns
    -------
    name : str or None
        Name of person.

    Examples
    --------
    >>> entity = wb_get_rest_entity('Q8219')  # doctest: +SKIP
    >>> name = rest_entity_to_name(entity, ['en', 'mul'])  # doctest: +SKIP
    >>> name == 'Uta Frith'  # doctest: +SKIP
    True

    """
    if languages is None:
        languages = ['en', 'mul']

    if 'labels' in entity:
        labels = entity['labels']
        for language in languages:
            if language in labels:
                return labels[language]

        for label in labels.values():
            return label['value']

    return None


def entity_to_pages(entity):
    """Extract pages of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    pages : str
        Pages as string. An empty string is returned if the field is not set.

    Examples
    --------
    >>> entities = wb_get_entities(['Q24239902'])  # doctest: +SKIP
    >>> pages = entity_to_pages(entities['Q24239902'])  # doctest: +SKIP
    >>> pages == '900-901'  # doctest: +SKIP
    True

    """
    for statement in entity['claims'].get('P304', []):
        pages = statement['mainsnak']['datavalue']['value']
        return pages

    return ''


def entity_to_title(entity):
    """Extract title from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item.

    Returns
    -------
    title : str or None
        Title as string. If the title is not set then None is returned.

    """
    for statement in entity['claims'].get('P1476', []):
        title = statement['mainsnak']['datavalue']['value']['text']
        return title
    return None


def entity_to_volume(entity):
    """Extract volume of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    volume : str
        Volume as string. An empty string is returned if the field is not set.

    Examples
    --------
    >>> entities = wb_get_entities(['Q21172284'])  # doctest: +SKIP
    >>> volume = entity_to_volume(entities['Q21172284'])  # doctest: +SKIP
    >>> volume == '12'  # doctest: +SKIP
    True

    """
    for statement in entity['claims'].get('P478', []):
        volume = statement['mainsnak']['datavalue']['value']
        return volume

    return ''


def entity_to_year(entity):
    """Extract year of publication from entity.

    Parameters
    ----------
    entity : dict
        Dictionary with Wikidata item

    Returns
    -------
    year : str or None
        Year as string.

    """
    for statement in entity['claims'].get('P577', []):
        date = statement['mainsnak']['datavalue']['value']['time']
        year = date[1:5]
        return year
    return None


def search(query, page=0, limit=10):
    """Search Wikidata.

    Parameters
    ----------
    query : str
        Query string.
    page : int, optional
        Number of current page.
    limit : int, optional
        Number of maximum search results to return.

    Returns
    -------
    result : dict

    """
    params = {
        'action': 'wbsearchentities',
        'limit': limit,
        'format': 'json',
        'language': "en",
        'search': query,
        'continue': page,
    }

    # Query the Wikidata API
    response = _shared_session.get(
        "https://www.wikidata.org/w/api.php",
        params=params,
        timeout=10)

    # Convert the response
    response_data = response.json()
    items = response_data['search']
    results = [
        {
            'q': item['title'],
            'description': item.get('description', "No description provided"),
            'label': item['label']
        }
        for item in items
    ]

    data = {'results': results}

    search_continue = response_data.get('search-continue', None)
    if search_continue:
        data['next_page'] = search_continue
    if (int(page) - limit) >= 0:
        data['prev_page'] = int(page) - limit
    return data


def main():
    """Handle command-line arguments."""
    from docopt import docopt

    arguments = docopt(__doc__)

    if arguments['get']:
        qs = arguments['<qs>']
        entities = wb_get_entities(qs)
        for q in qs:
            print(entities[q])

    elif arguments['q-to-classes']:
        q = arguments['<q>']
        entity = wb_get_rest_entity(q)
        classes = rest_entity_to_classes(entity)
        for class_ in classes:
            print(class_)

    elif arguments['q-to-name']:
        q = arguments['<q>']
        entity = wb_get_rest_entity(q)
        print(rest_entity_to_name(entity))

    elif arguments['search']:
        query = arguments['<query>']
        limit = int(arguments['--limit'])
        results = search(query, limit=limit)['results']
        for item in results:
            print("{q} {description}".format(**item))


if __name__ == '__main__':
    main()
