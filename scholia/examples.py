"""examples.

Examples shown on the landing pages.

Each aspect configures its own examples in a JSON file with the name of the
aspect, in ``scholia/app/examples/``, e.g. ``chemical-class.json``::

    {"groups": [
        {"kind": "profile",
         "title": "Single items",
         "intro": "Optional HTML above the examples.",
         "examples": [
             {"link": "/chemical-class/Q41581",
              "label": "alkane",
              "text": "Optional HTML that describes the example."}]}]}

The landing page of the aspect shows all groups. The front page shows a
selection of the examples of all aspects, see :func:`front_page_examples`. It
uses the groups with one of the :data:`KINDS`; a group without a ``kind`` is
only shown on the landing page of the aspect. Links start with a slash for
pages of Scholia, also in the HTML.

"""

import json

from functools import lru_cache
from itertools import zip_longest
from os import listdir
from os.path import dirname, exists, join, splitext

from .config import config

EXAMPLES_DIRECTORY = join(dirname(__file__), 'app', 'examples')

#: The kinds of examples on the front page, each with its own card: pages of
#: a single item, pages that combine items, and lookups of an identifier.
KINDS = ('profile', 'combination', 'redirect')


@lru_cache(maxsize=None)
def aspect_examples(aspect):
    """Return the examples of an aspect.

    Parameters
    ----------
    aspect : str
        Aspect name as in the URL, e.g. 'chemical-class'.

    Returns
    -------
    groups : list of dict
        Groups with 'title' and 'examples', and optionally 'kind' and 'intro'.
        Empty if the aspect has no examples.

    Examples
    --------
    >>> aspect_examples('chemical-class')[0]['examples'][0]['label']
    'alkane'
    >>> aspect_examples('no-such-aspect')
    []

    """
    filename = join(EXAMPLES_DIRECTORY, aspect + '.json')
    if not exists(filename):
        return []
    with open(filename, encoding='utf-8') as file:
        return json.load(file)['groups']


def ordered_aspects():
    """Return the aspects with examples, in the order for the front page.

    Returns
    -------
    aspects : list of str
        First the aspects in the [landing-page] section of the configuration,
        then the others, alphabetically.

    Examples
    --------
    >>> 'chemical' in ordered_aspects()
    True

    """
    available = sorted(splitext(filename)[0]
                       for filename in listdir(EXAMPLES_DIRECTORY)
                       if filename.endswith('.json'))
    names = config['landing-page'].get('aspects').replace('\n', ',').split(',')
    first = [name.strip().lower().replace('_', '-') for name in names]
    first = [name for name in dict.fromkeys(first) if name in available]
    return first + [name for name in available if name not in first]


def front_page_examples(is_enabled=None):
    """Return the examples for the front page.

    The aspects take turns: first the first example of each aspect, then the
    second of each, until there are as many as configured in the
    [landing-page] section. So, with only a few aspects enabled, each of them
    shows more examples.

    Parameters
    ----------
    is_enabled : callable, optional
        Function that tells whether the instance shows an aspect, given its
        name. Examples that link to an aspect that is not shown are left out.
        It is also called with other first parts of a link, such as 'orcid',
        and should return True for these [default: all aspects are shown].

    Returns
    -------
    examples : dict
        List of examples for each of the KINDS. An example is a dict as in
        the JSON file, with its 'aspect' added.

    Examples
    --------
    >>> examples = front_page_examples(lambda name: name != 'author')
    >>> 'author' in [example['aspect'] for example in examples['profile']]
    False

    """
    def is_shown(example):
        # /organization/Q1305486/topic/Q68854 needs two aspects
        names = example['link'].strip('/').split('/')[::2]
        return all(is_enabled(name) for name in names)

    aspects = [aspect for aspect in ordered_aspects()
               if is_enabled is None or is_enabled(aspect)]
    selection = {}
    for kind in KINDS:
        per_aspect = [
            [dict(example, aspect=aspect)
             for group in aspect_examples(aspect) if group.get('kind') == kind
             for example in group['examples']
             if is_enabled is None or is_shown(example)]
            for aspect in aspects]
        examples = [example for turn in zip_longest(*per_aspect)
                    for example in turn if example is not None]
        number = config['landing-page'].getint(kind + 's')
        selection[kind] = examples[:number]
    return selection
