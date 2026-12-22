Running Scholia
===============

This page describes what a Scholia instance needs besides the web
application itself.

Aspect cache
------------

The aspect cache holds the Scholia aspect (author, work, chemical, ...) of
each Wikidata item, so it can be looked up without asking Wikidata. It is
one file of about 150 MB, built from SPARQL queries by:

.. code-block:: sh

    $ scholia refresh-aspect-cache

Items get an aspect from their 'instance of' (P31) values, using the class
lists in ``scholia/aspectclasses.py``. Items that match none of them, and
items created after the last refresh, are not in the cache.

How Scholia uses the cache
~~~~~~~~~~~~~~~~~~~~~~~~~~

A URL with only an item, such as ``/Q42``, redirects to the page of the
item's aspect, such as ``/author/Q42``. Scholia takes that aspect from the
cache. Items that are not in the cache go to the topic aspect, from where
users can switch to any other aspect. Some redirects from other
identifiers end there too, such as ``/twitter/...``.

The web application checks once a minute whether the file was replaced by
a refresh, so it needs no restart. Without a cache file, every item goes to
the topic aspect. The log then has a warning, as it has when the cache is
more than two days old.

Configuration
~~~~~~~~~~~~~

The ``[aspect-cache]`` section of ``scholia.ini`` sets:

``path``
    The cache file, by default ``aspect-cache.bin`` in the working
    directory. ``--output`` overrides it.

``endpoint``
    SPARQL endpoint with all items except scholarly articles, by default
    https://query-next.wikidata.org/sparql.

``scholarly_endpoint``
    SPARQL endpoint with the scholarly articles, by default
    https://query-scholarly-next.wikidata.org/sparql. Its items are all
    stored as 'work'.

``page_size``
    Number of items per query, by default 5000000. Larger results are
    fetched in several queries.

Some aspects only
~~~~~~~~~~~~~~~~~

An instance that shows only a few aspects can build a smaller cache,
much faster:

.. code-block:: sh

    $ scholia refresh-aspect-cache --aspects=chemical,chemical_class

Items of other aspects are then not in the cache.

Run time
~~~~~~~~

In December 2026:

* Chemical and chemical class aspects: about 1.4 million items, under
  10 seconds.
* All aspects: about 70 million items, including 46 million scholarly
  articles: estimated at a few minutes, from the speed of the queries.

The command needs about 200 MB of memory. It writes a new file next to the
old one and renames it when done, so the old cache stays in use until the
new one is complete. If a query fails, the command stops with an error and
keeps the old cache.

Refreshing the cache
--------------------

The cache should be refreshed regularly, e.g. once a day, so that it
follows changes in Wikidata. How depends on where Scholia runs.

Toolforge
~~~~~~~~~

On `Toolforge <https://toolforge.org/>`_, the refresh runs as a scheduled
job of the `jobs framework
<https://wikitech.wikimedia.org/wiki/Help:Toolforge/Running_jobs>`_. The
commands below are run as the tool (``become <tool>``) on the bastion. They
assume the Scholia source is in ``$HOME/www/python/src``, as for a Python
web service.

1. Set the path of the cache in the tool's ``scholia.ini``, as an absolute
   path, so the job and the web service use the same file. Jobs start in
   the tool's home directory, which is shared with the web service:

   .. code-block:: ini

       [aspect-cache]
       path = /data/project/<tool>/aspect-cache.bin

   Scholia reads the first ``scholia.ini`` it finds in the working
   directory, ``~/etc/`` and ``~/``. A job starts in the home directory, so
   it does not see a ``scholia.ini`` in ``www/python/src``: keep the file in
   ``~/etc/`` or ``~/`` instead.

2. Create a virtual environment for jobs, with Scholia installed. It must
   be created in a job with the same image as the scheduled job:

   .. code-block:: sh

       $ toolforge jobs run bootstrap-venv --image python3.13 --wait \
           --command "python3 -m venv pyvenv && pyvenv/bin/pip install -e www/python/src"

   Because of ``-e``, the job uses the source in ``www/python/src``, so
   updating that source also updates the job. Run this again when
   ``requirements.txt`` changes.

3. Schedule the refresh once a day:

   .. code-block:: sh

       $ toolforge jobs run aspect-cache --image python3.13 \
           --schedule "@daily" --timeout 3600 --emails onfailure \
           --command "pyvenv/bin/scholia refresh-aspect-cache"

   Toolforge picks the time of day of ``@daily`` itself. The default
   memory of a job, 512 MiB, is enough.

4. Build the cache right away instead of waiting for the schedule, and
   check the result:

   .. code-block:: sh

       $ toolforge jobs restart aspect-cache
       $ toolforge jobs list
       $ tail aspect-cache.err

   The progress is logged to ``aspect-cache.err`` in the tool's home
   directory; the file grows with each run.

An instance that shows only some aspects adds ``--aspects=...`` to the
command of step 3, see `Some aspects only`_.

Docker
~~~~~~

``docker-compose.yml`` has a service ``aspect-cache`` that refreshes the
cache once a day, and an hour after a failed refresh. The web application
services depend on it, so it starts with them:

.. code-block:: sh

    $ docker compose up webapp

All services mount the checkout at ``/scholia`` and start in that
directory, so the cache is ``aspect-cache.bin`` in the checkout, unless
``scholia.ini`` sets another ``path``. The container runs as root, so the
file is owned by root.

The first refresh starts with the service. Its progress is in the log:

.. code-block:: sh

    $ docker compose logs -f aspect-cache

To build the cache for some aspects only, add ``--aspects=...`` to the
``command`` of the service, see `Some aspects only`_.

Own server
~~~~~~~~~~

On a server of your own, run the refresh from cron or a systemd timer, as
the user that runs Scholia. The examples assume Scholia is installed in a
virtual environment in ``/srv/scholia/venv`` and that ``/srv/scholia`` holds
``scholia.ini``. The refresh starts in that directory, so it reads the same
``scholia.ini`` as the web application and a relative ``path`` ends up in
the same place.

With cron, add a line like this with ``crontab -e``:

.. code-block:: text

    17 3 * * * cd /srv/scholia && venv/bin/scholia refresh-aspect-cache >> aspect-cache.log 2>&1

With systemd, create ``/etc/systemd/system/scholia-aspect-cache.service``:

.. code-block:: ini

    [Unit]
    Description=Refresh the Scholia aspect cache
    Wants=network-online.target
    After=network-online.target

    [Service]
    Type=oneshot
    User=scholia
    WorkingDirectory=/srv/scholia
    ExecStart=/srv/scholia/venv/bin/scholia refresh-aspect-cache

and ``/etc/systemd/system/scholia-aspect-cache.timer``:

.. code-block:: ini

    [Unit]
    Description=Refresh the Scholia aspect cache daily

    [Timer]
    OnCalendar=daily
    RandomizedDelaySec=1h
    Persistent=true

    [Install]
    WantedBy=timers.target

Then enable the timer, build the cache right away, and check the result:

.. code-block:: sh

    $ sudo systemctl daemon-reload
    $ sudo systemctl enable --now scholia-aspect-cache.timer
    $ sudo systemctl start scholia-aspect-cache.service
    $ journalctl -u scholia-aspect-cache.service

``Persistent=true`` makes a refresh missed while the server was off run at
the next boot. A failed refresh is retried the next day; ``systemctl
status scholia-aspect-cache.service`` shows whether the last one failed.

To build the cache for some aspects only, add ``--aspects=...`` to the
command, see `Some aspects only`_.

First install and development
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

On a new installation, and for development, build the cache once by hand,
in the directory you start Scholia from:

.. code-block:: sh

    $ scholia refresh-aspect-cache
    $ scholia run

The same works with ``python -m scholia refresh-aspect-cache`` from a
checkout, also in Gitpod. For all aspects this takes a few minutes. When
working on some aspects only, ``--aspects=...`` is much faster, see `Some
aspects only`_. The file ``aspect-cache.bin`` is ignored by git.

Until the cache exists, ``/Q...`` URLs lead to the topic aspect. A
development copy needs no regular refresh: run the command again when the
cache should follow newer Wikidata data.
