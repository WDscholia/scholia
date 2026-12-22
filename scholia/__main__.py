"""query.

Usage:
  scholia arxiv-to-quickstatements [options] <arxiv>
  scholia orcid-to-q <orcid>
  scholia string-to-type <string>
  scholia refresh-aspect-cache [options]
  scholia run

Options:
  -o --output=file     Output filename, default output to stdout. For
                       refresh-aspect-cache: the cache file, default from
                       the [aspect-cache] section of scholia.ini
  --aspects=<aspects>  Comma-separated aspects to include in the cache,
                       e.g. chemical,chemical_class [default: all]

Examples
--------
  $ python -m scholia orcid-to-q 0000-0001-6128-3356
  Q20980928

  $ python -m scholia refresh-aspect-cache --aspects=chemical,chemical_class

References
----------
  https://wikidata-todo.toolforge.org/quick_statements.php

"""


from __future__ import absolute_import, division, print_function

import os

from . import arxiv
from .qs import paper_to_quickstatements
from .query import orcid_to_qs
from .utils import string_to_type


def main():
    """Handle command-line interface."""
    from docopt import docopt

    arguments = docopt(__doc__)

    if arguments['refresh-aspect-cache']:
        # Handled before --output is opened below, which would leave an
        # empty, invalid cache file if the refresh fails.
        import logging
        from .aspectcache import parse_aspects, refresh
        logging.basicConfig(level=logging.INFO,
                            format='%(asctime)s %(message)s')
        refresh(path=arguments['--output'],
                aspects=parse_aspects(arguments['--aspects']))
        return

    if arguments['--output']:
        output_filename = arguments['--output']
        output_file = os.open(output_filename, os.O_RDWR | os.O_CREAT)
    else:
        # stdout
        output_file = 1

    output_encoding = 'utf-8'

    if arguments['arxiv-to-quickstatements']:
        arxiv_id = arguments['<arxiv>']
        metadata = arxiv.get_metadata(arxiv_id)
        quickstatements = paper_to_quickstatements(metadata)
        os.write(output_file, quickstatements.encode(output_encoding))

    elif arguments['orcid-to-q']:
        qs = orcid_to_qs(arguments['<orcid>'])
        if len(qs) > 0:
            print(qs[0])

    elif arguments['string-to-type']:
        type = string_to_type(arguments['<string>'])
        print(type)

    elif arguments['run']:
        from .app import create_app
        app = create_app(
            text_to_topic_q_text_enabled=False,
            third_parties_enabled=True,
        )
        app.config['APPLICATION_ROOT'] = '/'
        app.run(debug=True, port=8100)


if __name__ == '__main__':
    main()
