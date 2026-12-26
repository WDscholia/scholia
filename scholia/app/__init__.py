"""app."""


from __future__ import absolute_import, division, print_function

from flask import Flask
from flask_bootstrap import Bootstrap, StaticCDN
from werkzeug.middleware.proxy_fix import ProxyFix

from ..aspectcache import AspectLookup
from ..config import config
from ..query import set_retries
from ..text import TextToTopicQText
from ..aspects import FALLBACK_ASPECT, parse_enabled_aspects


def create_app(text_to_topic_q_text_enabled=True, third_parties_enabled=False,
               enabled_aspects=None):
    """Create webapp.

    Factory for webapp.

    Parameters
    ----------
    text_to_topic_q_text_enabled : bool
        Determines whether the text-to-topics functionality should be enabled.
        The loading of the matching model takes long time and it may be
        convenient during development to disable the functionality
        [default: true].
    third_parties_enabled : bool
        Determines whether third-party webservices can be enabled.
        Due to privacy reason this is disabled by default [default: false].
    enabled_aspects : str or iterable of str, optional
        Aspects to show, e.g., 'chemical, chemical-class', or 'all'. The
        topic aspect is always enabled, but the front page and the menu bar
        only show it if it is listed. If not given, the 'enabled' option of
        the [aspects] section in scholia.ini is used [default: all].

    Returns
    -------
    app : flask.app.Flask
        Flask app object.

    """
    app = Flask(__name__)

    # Configure for proxy deployment
    app.wsgi_app = ProxyFix(
        app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1
    )

    Bootstrap(app)

    # Serve assets from wmflabs for privacy reasons
    app.extensions['bootstrap']['cdns']['jquery'] = StaticCDN()
    app.extensions['bootstrap']['cdns']['bootstrap'] = StaticCDN()

    from .views import main as main_blueprint
    from .views import page_not_found
    app.register_blueprint(main_blueprint)
    app.register_error_handler(404, page_not_found)

    app.text_to_topic_q_text_enabled = text_to_topic_q_text_enabled
    if text_to_topic_q_text_enabled:
        app.text_to_topic_q_text = TextToTopicQText()

    app.third_parties_enabled = third_parties_enabled

    # Aspect of each Wikidata item, for redirects from /<q>
    app.aspect_lookup = AspectLookup()

    if enabled_aspects is None:
        enabled_aspects = config['aspects'].get('enabled', 'all')
    app.listed_aspects = parse_enabled_aspects(enabled_aspects,
                                               fallback=False)
    app.enabled_aspects = (
        None if app.listed_aspects is None
        else app.listed_aspects | {FALLBACK_ASPECT})

    # Last, so that loading the topic labels above can still retry: no
    # visitor is waiting for that
    set_retries(config['requests'].getint('web_retries'))

    return app
