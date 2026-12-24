"""Test the examples of the landing pages.

The tests need no network.

"""

from os import listdir
from os.path import splitext

import pytest

from scholia.config import config
from scholia.examples import (EXAMPLES_DIRECTORY, KINDS, aspect_examples,
                              front_page_examples, ordered_aspects)

ASPECTS = [splitext(filename)[0] for filename in listdir(EXAMPLES_DIRECTORY)]
CHEMISTRY = ['chemical', 'chemical-class', 'chemical-element', 'topic']


def is_chemistry(name):
    """Return whether a small instance shows an aspect."""
    return name not in ASPECTS + ['organizations'] or name in CHEMISTRY


@pytest.fixture
def client():
    """Return a test client."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    # All aspects, whatever a scholia.ini in the working directory says
    return create_app(text_to_topic_q_text_enabled=False,
                      enabled_aspects='all').test_client()


@pytest.mark.parametrize('aspect', ASPECTS)
def test_example_file(aspect):
    """Test the structure of the example files."""
    groups = aspect_examples(aspect)
    assert groups
    for group in groups:
        assert set(group) <= {'kind', 'title', 'intro', 'examples'}
        assert group.get('kind') in KINDS + (None,)
        assert group['title'] and group['examples']
        for example in group['examples']:
            assert {'link', 'label'} <= set(example) <= {'link', 'label',
                                                         'text'}
            assert example['link'].startswith(('/', 'https://'))


@pytest.mark.parametrize('aspect', ASPECTS)
def test_aspect_page_shows_all_examples(client, aspect):
    """Test the landing pages of the aspects, also with a URL prefix."""
    links = [example['link'] for group in aspect_examples(aspect)
             for example in group['examples']]
    endpoint = 'app.show_{}_index'.format(aspect.replace('-', '_'))
    path = next(rule.rule for rule in client.application.url_map.iter_rules()
                if rule.endpoint == endpoint)
    for prefix in ['', '/scholia']:
        response = client.get(path, headers={'X-Forwarded-Prefix': prefix})
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        for link in links:
            url = link if link.startswith('https:') else prefix + link
            assert 'href="{}"'.format(url) in html


def test_front_page(client):
    """Test that the front page shows the selected examples."""
    html = client.get('/').get_data(as_text=True)
    for examples in front_page_examples().values():
        for example in examples:
            assert 'href="{}"'.format(example['link']) in html


def test_front_page_numbers():
    """Test the numbers of examples, and that the aspects take turns."""
    examples = front_page_examples()
    for kind in KINDS:
        assert len(examples[kind]) == config['landing-page'].getint(kind + 's')
    assert ([example['aspect'] for example in examples['profile']]
            == ordered_aspects()[:len(examples['profile'])])


def test_front_page_with_few_aspects():
    """Test that a few aspects still fill the front page."""
    examples = front_page_examples(is_chemistry)
    assert len(examples['profile']) == 6
    assert len(examples['redirect']) == 6
    for selected in examples.values():
        assert {example['aspect'] for example in selected} <= set(CHEMISTRY)
    # Of the topic aspect, but also needs the organization aspect
    assert not any('/organization' in example['link']
                   for example in examples['combination'])


def test_configuration(monkeypatch):
    """Test the [landing-page] section."""
    monkeypatch.setitem(config['landing-page'], 'aspects',
                        'chemical_class, nonsense')
    monkeypatch.setitem(config['landing-page'], 'profiles', '1')
    monkeypatch.setitem(config['landing-page'], 'combinations', '0')
    examples = front_page_examples()
    assert [example['label'] for example in examples['profile']] == ['alkane']
    assert examples['combination'] == []
