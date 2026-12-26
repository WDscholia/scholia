"""Tests for restricting a Scholia instance to some aspects."""

import pytest

from scholia.aspects import (KNOWN_ASPECTS, NAVBAR_MENUS, navbar_menus,
                             normalize_aspect, parse_enabled_aspects)


def test_parse_enabled_aspects():
    """Test parsing of the [aspects] enabled option."""
    assert parse_enabled_aspects('all') is None
    assert parse_enabled_aspects('') is None
    assert parse_enabled_aspects('chemical,\nchemical_class') == frozenset(
        ['chemical', 'chemical-class', 'topic'])
    assert parse_enabled_aspects(['author']) == frozenset(['author', 'topic'])
    assert parse_enabled_aspects(['author'], fallback=False) == frozenset(
        ['author'])
    with pytest.raises(ValueError):
        parse_enabled_aspects('chemical, nonsense')


def test_normalize_aspect():
    """Test mapping of names and URL path segments to aspects."""
    assert normalize_aspect('chemical-class') == 'chemical-class'
    assert normalize_aspect('clinical_trial') == 'clinical-trial'
    assert normalize_aspect('podcast-season') == 'podcast'
    assert normalize_aspect('works') == 'work'
    assert normalize_aspect('search') is None
    assert normalize_aspect('<regex(r"Q[1-9]\\d*"):q>') is None


def test_navbar_menus():
    """Test that the navigation bar only lists enabled aspects."""
    assert len(navbar_menus(None)) == 9

    menus = navbar_menus(parse_enabled_aspects('chemical, chemical-class'))
    assert [menu['label'] for menu in menus] == ['Topic', 'Chemistry']
    assert [item['endpoint'] for item in menus[1]['items']] == [
        'app.show_chemical_index', 'app.show_chemical_class_index']


def test_navbar_hierarchy():
    """Test that each aspect is in exactly one menu."""
    aspects = [aspect for _, _, items in NAVBAR_MENUS for _, aspect in items]
    assert sorted(aspects) == sorted(KNOWN_ASPECTS)


@pytest.fixture
def client():
    """Return a test client for an instance with two chemistry aspects."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    app = create_app(text_to_topic_q_text_enabled=False,
                     enabled_aspects='chemical, chemical-class')
    app.config['TESTING'] = True
    return app.test_client()


def test_enabled_aspects_are_served(client, monkeypatch):
    """Test that the pages of enabled aspects are served."""
    # The chemical pages look up the SMILES in Wikidata
    monkeypatch.setattr('scholia.app.views.wb_get_rest_entity',
                        lambda q: {'statements': {}})
    for path in ['/', '/chemical/', '/chemical-class/', '/topic/',
                 '/chemical/Q2270', '/chemical-class/Q11173', '/topic/Q2270']:
        assert client.get(path).status_code == 200, path


def test_disabled_aspects_fall_back_to_topic(client):
    """Test that items of disabled aspects are shown as topics."""
    response = client.get('/author/Q80')
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/topic/Q80')

    response = client.get('/podcast-episode/Q80')
    assert response.headers['Location'].endswith('/topic/Q80')


def test_disabled_aspect_pages_are_not_found(client):
    """Test that other pages of disabled aspects give a 404."""
    for path in ['/author/', '/authors/Q80,Q81', '/author/Q80/curation',
                 '/organization/Q1/topic/Q2', '/author/Q80/latest-works/rss']:
        assert client.get(path).status_code == 404, path


def test_q_redirect_falls_back_to_topic(client, monkeypatch):
    """Test that /Q... redirects items of disabled aspects to topic."""
    class FakeLookup:
        def aspect(self, q, default='topic'):
            return {'Q80': 'author', 'Q11173': 'chemical_class'}[q]

    monkeypatch.setattr(client.application, 'aspect_lookup', FakeLookup())
    response = client.get('/Q80')
    assert response.headers['Location'].endswith('/topic/Q80')

    response = client.get('/Q11173')
    assert response.headers['Location'].endswith('/chemical-class/Q11173')


def test_statistics_only_lists_enabled_aspects(client, monkeypatch):
    """Test that the items per aspect leave out disabled aspects."""
    class FakeLookup:
        def status(self):
            return {'created': '2026-12-22T00:00:00+00:00',
                    'rows': {'chemical': 1111, 'chemical_class': 2222,
                             'work': 3333, 'podcast_season': 4444}}

    monkeypatch.setattr(client.application, 'aspect_lookup', FakeLookup())
    html = client.get('/statistics').get_data(as_text=True)
    assert '1,111' in html
    assert '2,222' in html
    assert '3,333' not in html
    assert '4,444' not in html
    assert 'Works include' not in html


def test_front_page_only_shows_enabled_aspects(client):
    """Test that the examples on the front page leave out disabled aspects."""
    html = client.get('/').get_data(as_text=True)
    examples = html[html.index('<h2>Examples</h2>'):]
    for link in ['/chemical/Q18216', '/chemical-class/Q41581',
                 '/pubchem/14123361']:
        assert 'href="{}"'.format(link) in examples
    for path in ['/author', '/organization', '/use/', '/venue/', '/orcid/',
                 '/ror/', '/doi/', '/chemical-element/']:
        assert 'href="{}'.format(path) not in examples


@pytest.mark.parametrize('enabled, shown', [
    ('chemical', False), ('chemical, topic', True), ('all', True)])
def test_topic_is_shown_only_if_listed(enabled, shown):
    """Test that topic works as fallback without being advertised."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    client = create_app(text_to_topic_q_text_enabled=False,
                        enabled_aspects=enabled).test_client()
    html = client.get('/').get_data(as_text=True)
    assert ('<a href="topic/">topics</a>' in html) == shown
    assert ('href="/topic/Q84263196"' in html) == shown
    assert ('href="/topics/' in html) == (enabled == 'chemical, topic')
    navbar = html[html.index('<nav '):html.index('</nav>')]
    assert ('href="/topic/"' in navbar) == shown
    assert 'href="/chemical/"' in navbar
    assert client.get('/topic/Q2270').status_code == 200


def test_aspect_page_has_no_examples_of_disabled_aspects(client):
    """Test that the topic page does not link to pages that give a 404."""
    html = client.get('/topic/').get_data(as_text=True)
    assert 'href="/topic/Q84263196"' in html
    assert 'href="/organization/Q1305486/topic/Q68854"' not in html
    assert 'href="/use/"' not in html


@pytest.mark.parametrize('enabled', ['chemical, chemical-class', 'all'])
def test_navbar_is_the_same_on_all_pages(enabled):
    """Test the menu bar on the landing pages, item pages and error pages."""
    pytest.importorskip('flask_bootstrap')
    from scholia.app import create_app
    app = create_app(text_to_topic_q_text_enabled=False,
                     enabled_aspects=enabled)
    client = app.test_client()
    paths = [rule.rule for rule in app.url_map.iter_rules()
             if rule.endpoint.endswith('_index') and not rule.arguments]
    paths += ['/', '/about', '/faq', '/statistics', '/topic/Q2270',
              '/no-such-page']
    navbars = set()
    for path in paths:
        response = client.get(path)
        if response.status_code not in (200, 404):
            continue
        html = response.get_data(as_text=True)
        assert html.count('<nav ') == 1, path
        navbar = html[html.index('<nav '):html.index('</nav>')]
        # The front page has its own search box
        navbars.add(navbar[:navbar.index('</ul>')])
    assert len(navbars) == 1
    assert 'href="/chemical/"' in navbars.pop()


def test_navbar_and_robots_only_list_enabled_aspects(client):
    """Test that navigation and robots.txt leave out disabled aspects."""
    html = client.get('/chemical/').get_data(as_text=True)
    assert 'href="/chemical-class/"' in html
    assert 'href="/author/"' not in html
    assert '"enabledAspects": ["chemical", "chemical-class", "topic"]' in html

    robots = client.get('/robots.txt').get_data(as_text=True)
    assert 'Allow: /topic/$' in robots
    assert 'Allow: /author/$' not in robots
