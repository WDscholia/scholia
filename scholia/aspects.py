"""aspects.

Which Scholia aspects an instance shows, as set in the [aspects] section of
scholia.ini, for example::

    [aspects]
    enabled = chemical, chemical-class

The default, ``all``, enables every aspect. The topic aspect is always
enabled, because items of a disabled aspect are shown as a topic. If it is
not listed, it is only that fallback: the front page and the menu bar do not
show it.

"""

# Aspects that can be switched off. The name is the first segment of the
# aspect's URL path, e.g., 'chemical-class' for /chemical-class/Q2393187.
KNOWN_ASPECTS = frozenset([
    'author', 'award', 'catalogue', 'chemical', 'chemical-class',
    'chemical-element', 'cito', 'clinical-trial', 'complex', 'country',
    'dataset', 'disease', 'event', 'event-series', 'gene', 'isotope',
    'language', 'lexeme', 'license', 'location', 'ontology', 'organization',
    'pathway', 'podcast', 'printer', 'project', 'protein', 'publisher',
    'retraction', 'series', 'software', 'sponsor', 'taxon', 'topic', 'use',
    'venue', 'wikiproject', 'work',
])

# The aspect that is always enabled and used for items of disabled aspects.
FALLBACK_ASPECT = 'topic'

# URL path segments that belong to another aspect.
ASPECT_ALIASES = {
    'authors': 'author',
    'countries': 'country',
    'organizations': 'organization',
    'podcast-episode': 'podcast',
    'podcast-season': 'podcast',
    'topics': 'topic',
    'uses': 'use',
    'venues': 'venue',
    'works': 'work',
}

# Navigation bar: (menu label, HTML id, [(item label, aspect), ...]).
# A menu with more than one item is a dropdown. All instances share this
# hierarchy; an instance leaves out the aspects that it does not show.
NAVBAR_MENUS = [
    ('Author', 'authorDropdown', [('Author', 'author')]),
    ('Work', 'workDropdown', [
        ('Work', 'work'),
        ('Venue', 'venue'),
        ('Series', 'series'),
        ('Catalogue', 'catalogue'),
        ('Dataset', 'dataset'),
        ('Podcast', 'podcast'),
        ('License', 'license'),
        ('CiTO', 'cito'),
        ('Retraction', 'retraction'),
    ]),
    ('Organization', 'organisationDropdown', [
        ('Organization', 'organization'),
        ('Publisher', 'publisher'),
        ('Printer', 'printer'),
        ('Sponsor', 'sponsor'),
    ]),
    ('Location', 'locationDropdown', [
        ('Location', 'location'),
        ('Country', 'country'),
    ]),
    ('Event', 'eventDropdown', [
        ('Event', 'event'),
        ('Event series', 'event-series'),
    ]),
    ('Project', 'projectDropdown', [
        ('Clinical trial', 'clinical-trial'),
        ('Project', 'project'),
        ('WikiProject', 'wikiproject'),
    ]),
    ('Award', 'awardDropdown', [('Award', 'award')]),
    ('Topic', 'topicDropdown', [
        ('General', 'topic'),
        ('Disease', 'disease'),
        ('Taxon', 'taxon'),
        ('Gene', 'gene'),
        ('Protein', 'protein'),
        ('Complex', 'complex'),
        ('Pathway', 'pathway'),
        ('Language', 'language'),
        ('Lexeme', 'lexeme'),
        ('Ontology', 'ontology'),
        ('Software', 'software'),
        ('Use', 'use'),
    ]),
    ('Chemistry', 'chemistryDropdown', [
        ('Chemical', 'chemical'),
        ('Chemical element', 'chemical-element'),
        ('Chemical class', 'chemical-class'),
        ('Isotope', 'isotope'),
    ]),
]


def normalize_aspect(name):
    """Return the aspect a name or URL path segment refers to.

    Parameters
    ----------
    name : str
        Aspect name, URL path segment or view-style name, e.g.,
        'chemical_class' or 'podcast-season'.

    Returns
    -------
    aspect : str or None
        Name of a known aspect, or None if the name is not an aspect.

    Examples
    --------
    >>> normalize_aspect('chemical_class')
    'chemical-class'
    >>> normalize_aspect('authors')
    'author'
    >>> normalize_aspect('search') is None
    True

    """
    name = name.strip().lower().replace('_', '-')
    name = ASPECT_ALIASES.get(name, name)
    return name if name in KNOWN_ASPECTS else None


def parse_enabled_aspects(value, fallback=True):
    """Parse the list of enabled aspects.

    Parameters
    ----------
    value : str or iterable of str
        Comma- or newline-separated aspect names, or 'all'.
    fallback : bool
        Whether to add the fallback aspect if it is not in the list
        [default: true].

    Returns
    -------
    enabled : frozenset of str or None
        Enabled aspects, or None if all aspects are enabled.

    Raises
    ------
    ValueError
        If a name is not a known aspect.

    Examples
    --------
    >>> sorted(parse_enabled_aspects('chemical, chemical_class'))
    ['chemical', 'chemical-class', 'topic']
    >>> sorted(parse_enabled_aspects('chemical', fallback=False))
    ['chemical']
    >>> parse_enabled_aspects('all') is None
    True

    """
    if isinstance(value, str):
        value = value.replace('\n', ',').split(',')
    names = [name.strip() for name in value if name.strip()]
    if not names or 'all' in [name.lower() for name in names]:
        return None

    enabled = set()
    for name in names:
        aspect = normalize_aspect(name)
        if aspect is None:
            raise ValueError(
                "Unknown aspect in [aspects] enabled: {}".format(name))
        enabled.add(aspect)
    if fallback:
        enabled.add(FALLBACK_ASPECT)
    return frozenset(enabled)


def navbar_menus(enabled):
    """Return the navigation bar menus for the enabled aspects.

    Parameters
    ----------
    enabled : frozenset of str or None
        Enabled aspects, or None if all aspects are enabled.

    Returns
    -------
    menus : list of dict
        Menus with 'label', 'id', 'dropdown' and 'items', where each item
        has a 'label' and an 'endpoint' for url_for. Menus without enabled
        items are left out.

    """
    menus = []
    for label, menu_id, items in NAVBAR_MENUS:
        shown = [
            {'label': item_label,
             'endpoint': 'app.show_{}_index'.format(aspect.replace('-', '_'))}
            for item_label, aspect in items
            if enabled is None or aspect in enabled
        ]
        if shown:
            menus.append({'label': label, 'id': menu_id,
                          'dropdown': len(items) > 1, 'items': shown})
    return menus
