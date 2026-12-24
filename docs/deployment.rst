Running Scholia
===============

This page describes how to run the Scholia web application, and what a
Scholia instance needs besides the web application itself.

Web application
---------------

scholia.ini
~~~~~~~~~~~

Scholia is configured with a file ``scholia.ini``. It reads the first one
it finds of:

1. ``scholia.ini`` in the working directory;
2. ``~/etc/scholia.ini``;
3. ``~/scholia.ini``.

The file only needs the settings that differ from the defaults in
``scholia/config.py``. For example, for an instance on Toolforge that
shows only the chemistry aspects:

.. code-block:: ini

    [query-server]
    sparql_endpoint = https://qlever.dev/api/wikidata
    sparql_editurl = https://wikidata-query-gui.scholia.wiki/#
    sparql_embedurl = https://wikidata-query-gui.scholia.wiki/embed.html#
    sparql_endpoint_name = WDQS

    [requests]
    user_agent = Scholia Chemistry (https://scholia-chemistry.toolforge.org/)

    [aspects]
    #enabled = all
    enabled = chemical, chemical-class

    [aspect-cache]
    path = /data/project/scholia-chemistry/aspect-cache.bin

The sections are:

``[query-server]``
    The SPARQL endpoint the pages query, the query editor and embed URLs
    for the links under each query, and the name of the endpoint shown
    with those links.

``[requests]``
    The User-Agent of Scholia's own requests to Wikidata and other
    services. Give each instance its own, with a full URL (``https://...``)
    or an email address, so that services can tell instances apart.
    Without one, Wikimedia's `rate limits
    <https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits>`_ are much
    stricter, and pages such as ``/orcid/...`` may fail.

``[aspects]``
    The aspects the instance shows, or ``all``. The topic aspect always
    works, because items of other aspects are shown as a topic. The front
    page and the menu bar only show it if it is listed.

``[landing-page]``
    The examples on the front page: how many ``profiles``, ``combinations``
    and ``redirects`` to show, and the ``aspects`` to take them from first,
    see `Examples on the landing pages`_.

``[aspect-cache]``
    The cache file, see `Aspect cache`_. On Toolforge use an absolute
    path, so that the web service and the cache job use the same file.

Examples on the landing pages
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Each aspect has its own examples, in a JSON file in
``scholia/app/examples/``, such as ``chemical-class.json``. The landing
page of the aspect shows all of them. See ``scholia/examples.py`` for the
format. After a change, restart the web application.

The front page shows some examples of each aspect. The aspects take turns:
first the first example of each aspect, then the second of each, and so on.
So put the best examples first in each file. The ``[landing-page]`` section
of ``scholia.ini`` sets the numbers, and which aspects go first. The other
aspects follow in alphabetical order:

.. code-block:: ini

    [landing-page]
    aspects = chemical, chemical-class, chemical-element
    profiles = 6
    combinations = 4
    redirects = 6

Toolforge
~~~~~~~~~

On `Toolforge <https://toolforge.org/>`_, Scholia runs as a web service
job of the `jobs framework
<https://wikitech.wikimedia.org/wiki/Help:Toolforge/Running_jobs>`_, with
the prebuilt ``python3.13`` image. Toolforge does not appear to accept
arbitrary Docker Hub images; this image matches the Python version of
Scholia's own ``Dockerfile``. These steps have not been tested on
Toolforge itself yet.

1. Log in and become the tool:

   .. code-block:: sh

       $ ssh login.toolforge.org
       $ become <tool>

2. Set up the code (first time only). The image contains only Python, so
   the code and its dependencies must be in the tool's home directory.
   These commands assume ``~/www/python/src`` does not exist yet:

   .. code-block:: sh

       $ mkdir -p ~/www/python
       $ git clone https://github.com/WDscholia/scholia ~/www/python/src
       $ cat > ~/www/python/src/app.py <<'EOF'
       from scholia.app import create_app

       app = create_app(text_to_topic_q_text_enabled=False)
       EOF

   uWSGI serves the ``app`` object of this ``app.py``. It turns off
   text-to-topics, see `Text-to-topics`_.

3. Create the virtual environment. Build it inside the webservice shell,
   not on the bastion: it must match the Python version of the image, so
   rebuild it when moving up from an older Python:

   .. code-block:: sh

       $ toolforge webservice python3.13 shell

   Inside that shell:

   .. code-block:: sh

       $ python3 -m venv ~/www/python/venv
       $ source ~/www/python/venv/bin/activate
       $ pip install --upgrade pip wheel
       $ pip install -r ~/www/python/src/requirements.txt
       $ exit

   Skip steps 2 and 3 if the tool already runs Scholia on Python 3.13.

4. Put the configuration, see `scholia.ini`_, in the tool's home
   directory, as ``/data/project/<tool>/scholia.ini``, and not in
   ``www/python/src``. The home directory does not depend on the working
   directory of the web service, the file stays out of the git checkout,
   and the aspect cache job finds the same file.

5. Start the web service. On a live tool, stopping the old web service
   takes the site down until the new job runs:

   .. code-block:: sh

       $ toolforge webservice stop    # only if the old web service still runs
       $ toolforge jobs run --webservice --image python3.13 --mem 2Gi

   ``--command``, ``--port`` and ``--publish`` are not needed: the port
   comes from the image's defaults, and web service jobs are always
   public. The site is then at ``https://<tool>.toolforge.org/``.

6. Manage it. The job should be named ``webservice``; ``toolforge jobs
   list`` confirms this:

   .. code-block:: sh

       $ toolforge jobs list
       $ toolforge jobs show webservice    # image, memory and status
       $ toolforge jobs logs webservice -f

   To update Scholia:

   .. code-block:: sh

       $ git -C ~/www/python/src pull
       $ toolforge jobs restart webservice

   If ``requirements.txt`` changed, first repeat the ``pip install -r``
   line of step 3, inside the webservice shell with the virtual
   environment activated.

Text-to-topics
^^^^^^^^^^^^^^

The ``app.py`` above turns this feature off. When it is on (Scholia's
default), every start downloads a large topic list from QLever, unless
``~/.scholia/text_to_topic_q_text.json`` exists. If that download fails,
the application can crash at start-up. To use the feature, change the last
line of ``app.py`` to:

.. code-block:: python

    app = create_app()

Replicas
^^^^^^^^

By default, one copy of the web service runs. With ``--replicas``, several
copies share the requests, so more requests are handled at the same time.
To change the number for a running web service, create the job again. The
site is down until the new job runs:

.. code-block:: sh

    $ toolforge jobs show webservice    # note the current options
    $ toolforge jobs delete webservice
    $ toolforge jobs run --webservice --image python3.13 --mem 2Gi \
        --replicas 2

Each copy reserves the full ``--mem``, so two copies of ``2Gi`` take 4 GiB
of the tool's quota. ``toolforge jobs quota`` shows what is left. Keep some
of it free for the aspect cache job, see `Refreshing the cache`_.

More copies do not help when pages are slow because the SPARQL endpoint
limits the number of requests (HTTP 429).

Memory
^^^^^^

With text-to-topics off, Scholia used about 47 MB in one process, in a
local test on Python 3.13 with Flask's test client, not on Toolforge.
``2Gi`` therefore looks generous. Memory use with text-to-topics on was
not measured, so keep ``2Gi`` for that.

More on Toolforge:
`Running jobs <https://wikitech.wikimedia.org/wiki/Help:Toolforge/Running_jobs>`__,
`Web <https://wikitech.wikimedia.org/wiki/Help:Toolforge/Web>`__ and
`Python web services <https://wikitech.wikimedia.org/wiki/Help:Toolforge/Web/Python>`__.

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
identifiers end there too, such as ``/twitter/...``. On an instance that
shows only some aspects (``[aspects]`` in `scholia.ini`_), items of the
other aspects go to the topic aspect as well.

The web application checks once a minute whether the file was replaced by
a refresh, so it needs no restart. Without a cache file, every item goes to
the topic aspect. The log then has a warning, as it has when the cache is
more than two days old.

The ``/backend`` page shows the state of the cache: when it was built, how
long ago, and how many rows it has, or that it is missing. With the header
``Accept: application/json``, it also gives the rows per aspect. The
``/statistics`` page shows the rows per aspect as a table, for the enabled
aspects only.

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

An instance that shows only a few aspects (``[aspects]`` in
`scholia.ini`_) can build a smaller cache, much faster, for those aspects:

.. code-block:: sh

    $ scholia refresh-aspect-cache --aspects=chemical,chemical-class

Items of other aspects are then not in the cache, and go to the topic
aspect, as they would anyway on that instance.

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
assume the Scholia source is in ``$HOME/www/python/src`` and its virtual
environment in ``$HOME/www/python/venv``, as for a Python web service. The
job uses that same source and virtual environment, so updating them for
the web service also updates the job. This needs the job to run with the
same image as the web service; ``toolforge jobs show webservice`` shows
that image.

1. Set the path of the cache in the tool's ``scholia.ini``, as an absolute
   path, so the job and the web service use the same file:

   .. code-block:: ini

       [aspect-cache]
       path = /data/project/<tool>/aspect-cache.bin

   Scholia reads the first ``scholia.ini`` it finds in the working
   directory, ``~/etc/`` and ``~/``. The job below runs in
   ``www/python/src``, so keep a single ``scholia.ini`` in one of these
   places.

2. Schedule the refresh once a day:

   .. code-block:: sh

       $ toolforge jobs run aspect-cache --image python3.13 \
           --schedule "@daily" --timeout 3600 --emails onfailure \
           --command "cd www/python/src && ../venv/bin/python -m scholia refresh-aspect-cache"

   Toolforge picks the time of day of ``@daily`` itself. The default
   memory of a job, 512 MiB, is enough.

3. Build the cache right away instead of waiting for the schedule, and
   check the result:

   .. code-block:: sh

       $ toolforge jobs restart aspect-cache
       $ toolforge jobs list
       $ tail aspect-cache.err

   The progress is logged to ``aspect-cache.err`` in the tool's home
   directory; the file grows with each run. Warnings of the web service
   about the cache, for example a missing file, are in its log:
   ``toolforge jobs logs webservice``.

An instance that shows only some aspects adds ``--aspects=...`` to the
command of step 2, see `Some aspects only`_.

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
