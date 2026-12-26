// https://stackoverflow.com/questions/6020714
function escapeHTML(html) {
    if (typeof html !== "undefined") {
        return html
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }
    else {
        return "";
    }
}

// http://stackoverflow.com/questions/1026069/
function capitalizeFirstLetter(string) {
    return string.charAt(0).toUpperCase() + string.slice(1);
}

// https://github.com/jbt/tiny-hashes/blob/b0ee6142d046c1c2987a0120ea9cf51c28d957dd/md5-min.js
// MIT License
md5 = (function () {
  for (var m = [], l = 0; 64 > l; ) m[l] = 0 | (4294967296 * Math.abs(Math.sin(++l)));
  return function (c) {
    var e,
      g,
      f,
      a,
      h = [];
    c = unescape(encodeURI(c));
    for (
      var b = c.length, k = [(e = 1732584193), (g = -271733879), ~e, ~g], d = 0;
      d <= b;

    )
      h[d >> 2] |= (c.charCodeAt(d) || 128) << (8 * (d++ % 4));
    h[(c = 16 * ((b + 8) >> 6) + 14)] = 8 * b;
    for (d = 0; d < c; d += 16) {
      b = k;
      for (a = 0; 64 > a; )
        b = [
          (f = b[3]),
          (e = b[1] | 0) +
            (((f =
              b[0] +
              [
                (e & (g = b[2])) | (~e & f),
                (f & e) | (~f & g),
                e ^ g ^ f,
                g ^ (e | ~f),
              ][(b = a >> 4)] +
              (m[a] + (h[([a, 5 * a + 1, 3 * a + 5, 7 * a][b] % 16) + d] | 0))) <<
              (b = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21][
                4 * b + (a++ % 4)
              ])) |
              (f >>> (32 - b))),
          e,
          g,
        ];
      for (a = 4; a; ) k[--a] = k[a] + b[a];
    }
    for (c = ''; 32 > a; )
      c += ((k[a >> 3] >> (4 * (1 ^ (a++ & 7)))) & 15).toString(16);
    return c;
  };
})();

function scroll() {
    let fragment = window.location.hash;
    if (fragment.length > 1) {
        fragment = document.getElementById(fragment.slice(1));
        if (fragment) {
            fragment.scrollIntoView();
        }
    }
}
/* scroll to anchor in case page has changed */
document.addEventListener('DOMContentLoaded', () => {setTimeout(scroll, 2000)});

function convertDataTableData(data, columns) {
    // Handle 'Label' columns.

    var convertedData = [];
    var convertedColumns = [];
    for (var i = 0; i < columns.length; i++) {
        var column = columns[i];
        if (column.slice(-11) == 'Description') {
            convertedColumns.push(column.slice(0, column.length - 11) + ' description');
        } else if (column.slice(-17) == 'ChemicalStructure') {
            convertedColumns.push(column.slice(0, column.length - 17) + ' structure');
        } else if (column.slice(-5) == 'Label') {
            // pass
        } else if (column.slice(-3) == 'Url') {
            // pass
        } else {
            convertedColumns.push(column);
        }
    }
    for (var i = 0 ; i < data.length ; i++) {
    var convertedRow = {};
    for (var key in data[i]) {
        if (key.slice(-11) == 'Description') {
        convertedRow[key.slice(0, key.length - 11) + ' description'] = data[i][key];

        } else if (
            key + 'Label' in data[i] &&
            key + 'Url' in data[i]
        ) {
            convertedRow[key] = '<a href="' +
            data[i][key + 'Url'] +
            '">' + data[i][key + 'Label'] + '</a>';

        } else if (key.slice(-17) == 'ChemicalStructure') {
            convertedRow[key.slice(0, key.length - 17) + ' structure'] = '<img loading="lazy" src="' +
            'https://cdkdepict.toolforge.org/depict/bow/svg?smi=' +
            encodeURIComponent(data[i][key]) +
            '&abbr=on&hdisp=bridgehead&showtitle=false&zoom=2&annotate=cip' +
            '" />';

        } else if (
            key + 'Label' in data[i] &&
            /^http/.test(data[i][key]) &&
            data[i][key].length > 30
        ) {
            convertedRow[key] = '<a href="../' +
            data[i][key].slice(31) +
            '">' + data[i][key + 'Label'] + '</a>';

        } else if (key.slice(-5) == 'Label') {
        // pass

        } else if (key + 'Url' in data[i]) {
            convertedRow[key] = '<a href="' +
            data[i][key + 'Url'] +
            '">' + data[i][key] + '</a>';

        } else if (key.slice(-3) == 'Url') {
        // pass

        } else if (key.slice(-3) == 'url') {
        // Convert URL to a link
            convertedRow[key] = "<a href='" +
            data[i][key] + "'>" +
            $("<div>").text(data[i][key]).html() + '</a>';

        } else if (key == 'orcid') {
        // Add link to ORCID website
            convertedRow[key] = '<a href="https://orcid.org/' +
            data[i][key] + '">' +
            data[i][key] + '</a>';

        } else if (key == 'doi') {
        // Add link to Crossref
            convertedRow[key] = '<a href="https://doi.org/' +
            encodeURIComponent(data[i][key]) + '">' +
            $("<div>").text(data[i][key]).html() + '</a>';

        } else {
            var convertedRowValue = data[i][key];
            if (convertedRowValue.startsWith("http://www.wikidata.org/entity/Q")) {
                var qid = convertedRowValue.slice(31);
                convertedRowValue = '<a href="../' + qid + '">' + qid + '</a>';
            }
            convertedRow[key] = convertedRowValue;
        }
    }
    convertedData.push(convertedRow);
    }
    return { data: convertedData, columns: convertedColumns };
}


function entityToLabel(entity, language = 'en') {
    if (language in entity['labels']) {
        return entity['labels'][language].value;
    }

    // Fallback
    var languages = ['en', 'da', 'de', 'es', 'fr', 'jp',
        'nl', 'no', 'ru', 'sv', 'zh'];
    for (var lang in languages) {
        if (lang in entity['labels']) {
            return entity['labels'][lang].value;
        }
    }

    // Last resort
    return entity['id'];
}


function resize(element) {
    //width = document.getElementById("topics-works-matrix").clientWidth;
    var width = $(element)[0].clientWidth;
    d3.select(element).attr("width", width);
    console.log("resized with width " + width);
}

function addReloadButton(element, callback) {    
    var heading = element.previousElementSibling;

    var button = document.createElement('button');
    button.classList = 'btn btn-outline-secondary float-right';
    button.innerHTML = 'Reload';
    button.id = element.id + "-reload";
    button.addEventListener('click', callback);
    if (['H2', 'H3', 'H4'].includes(heading.tagName)) {
        button.classList = 'btn btn-outline-secondary float-right';
        heading.append(button);
    } else {
        button.classList = 'btn btn-outline-secondary d-block ml-auto';
        button.style = 'clear: both';
        element.insertAdjacentElement('beforebegin', button);
    }
}

// Queue for SPARQL requests, so that opening a page does not send many
// queries to the SPARQL endpoint at once: at most SPARQL_MAX_CONCURRENT
// requests run at the same time, and their starts are at least
// SPARQL_MIN_INTERVAL_MS milliseconds apart. After the n-th response with
// HTTP 429 (Too Many Requests) on a page, the next request waits another
// 2^(n-1) seconds: 1 s, 2 s, 4 s, ... A successful request that started
// after the last 429 resets this. Refused requests are not retried.
const SPARQL_MAX_CONCURRENT = 2;
const SPARQL_MIN_INTERVAL_MS = 200;

var sparqlQueue = [];
var sparqlRunning = 0;
var sparqlLastStart = 0;
var sparqlTimer = null;
var sparql429Count = 0;
var sparqlNotBefore = 0;
var sparqlLast429 = 0;


// Interaction gate: SPARQL queries wait until the visitor interacts with the
// page, so crawlers that do not interact send none. Scrolling and events
// made by scripts do not count. Set to false to turn this off.
const SPARQL_WAIT_FOR_INTERACTION = true;
const SPARQL_INTERACTION_EVENTS = [
    'pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart'];

var sparqlInteracted = !SPARQL_WAIT_FOR_INTERACTION;
var sparqlNotice = null;


function onSparqlInteraction(event) {
    // Open the gate on the first real interaction.
    if (sparqlInteracted || !event.isTrusted) return;
    sparqlInteracted = true;
    SPARQL_INTERACTION_EVENTS.forEach(function (type) {
        window.removeEventListener(type, onSparqlInteraction, true);
    });
    if (sparqlNotice !== null) {
        sparqlNotice.remove();
        sparqlNotice = null;
    }
    processSparqlQueue();
}


if (!sparqlInteracted) {
    SPARQL_INTERACTION_EVENTS.forEach(function (type) {
        window.addEventListener(type, onSparqlInteraction,
                                { capture: true, passive: true });
    });
}


function showSparqlInteractionNotice() {
    // Show the "Load data" notice, once.
    if (sparqlNotice !== null) return;
    if (!document.body) {
        document.addEventListener('DOMContentLoaded', showSparqlInteractionNotice);
        return;
    }
    sparqlNotice = document.createElement('div');
    sparqlNotice.className = 'alert alert-info sparql-interaction-notice';
    sparqlNotice.setAttribute('role', 'status');
    sparqlNotice.textContent = 'Scholia loads its data once you interact with the page. ';
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn btn-primary btn-sm';
    button.textContent = 'Load data';
    button.addEventListener('click', onSparqlInteraction);
    sparqlNotice.append(button);
    document.body.append(sparqlNotice);
}


function sparqlAjax(url, settings) {
    // Queue a SPARQL request. Takes the same arguments as $.ajax(url,
    // settings) or $.ajax(settings) and returns a promise that supports
    // .then(), .done(), .fail() and .always() like the jqXHR of $.ajax.
    if (typeof url === 'object') {
        settings = url;
        url = undefined;
    }
    var deferred = $.Deferred();
    sparqlQueue.push({ url: url, settings: settings || {}, deferred: deferred });
    processSparqlQueue();
    return deferred.promise();
}


function processSparqlQueue() {
    // Start the next queued SPARQL request if the limits allow it.
    if (sparqlTimer !== null || sparqlRunning >= SPARQL_MAX_CONCURRENT ||
        sparqlQueue.length === 0) {
        return;
    }
    if (!sparqlInteracted) {
        showSparqlInteractionNotice();
        return;
    }
    var wait = Math.max(sparqlLastStart + SPARQL_MIN_INTERVAL_MS,
                        sparqlNotBefore) - Date.now();
    if (wait > 0) {
        sparqlTimer = setTimeout(function () {
            sparqlTimer = null;
            processSparqlQueue();
        }, wait);
        return;
    }

    var request = sparqlQueue.shift();
    sparqlRunning++;
    sparqlLastStart = Date.now();
    var startedAt = sparqlLastStart;
    var jqXHR = (request.url === undefined)
        ? $.ajax(request.settings)
        : $.ajax(request.url, request.settings);
    jqXHR.done(function () {
        // A request that was already running when a 429 came in does not
        // show that the endpoint has recovered, so it does not reset.
        if (sparql429Count > 0 && startedAt > sparqlLast429) {
            sparql429Count = 0;
            sparqlNotBefore = 0;
        }
        request.deferred.resolveWith(this, arguments);
    }).fail(function (jqXHR) {
        if (jqXHR.status === 429) {
            sparql429Count++;
            sparqlLast429 = Date.now();
            var backoff = 1000 * Math.pow(2, sparql429Count - 1);
            sparqlNotBefore = Math.max(sparqlNotBefore, Date.now() + backoff);
            console.warn("SPARQL endpoint returned 429 (" + sparql429Count +
                         " so far): next query in " + backoff / 1000 + " s");
        }
        request.deferred.rejectWith(this, arguments);
    }).always(function () {
        sparqlRunning--;
        processSparqlQueue();
    });
    processSparqlQueue();
}


function sparqlToResponse2(endpointUrl, sparql, doneCallback) {
    var settings = {
        headers: { Accept: "application/sparql-results+json" },
        data: { query: sparql },
    };
    return sparqlAjax(endpointUrl, settings).then(doneCallback);
}


function sparqlDataToSimpleData(response) {
    // Convert long JSON data from SPARQL endpoint to short form
    let data = response.results.bindings;
    let columns = response.head.vars;
    var convertedData = [];
    for (var i = 0; i < data.length; i++) {
        var convertedRow = {};
        for (var key in data[i]) {
            convertedRow[key] = data[i][key]['value'];
        }
        convertedData.push(convertedRow);
    }
    return { data: convertedData, columns: columns };
}


function sparqlToDataTablePost2(url, editURL, sparql, element, filename, options = {}) {
    // Options: paging=
    if (!url) url = "https://query.wikidata.org/sparql";

    /* The edit URL needs a hashmark.  */
    if (!editURL) editURL = "https://query.wikidata.org/#";
    
    var paging = (typeof options.paging === 'undefined') ? true : options.paging;
    var sDom = (typeof options.sDom === 'undefined') ? 'lfrtip' : options.sDom;
    var sparqlEndpointName = (typeof options.sparqlEndpointName === 'undefined')
        ? window.jsConfig.sparqlEndpointName : options.sparqlEndpointName;

    // overwrite the central URLs of SPARQL specific URLs are found
    configFromSPARQL = extractConfig(sparql);
    if (configFromSPARQL["url"]) url = configFromSPARQL["url"];
    if (configFromSPARQL["editURL"]) editURL = configFromSPARQL["editURL"];
    if (configFromSPARQL["endpointName"]) sparqlEndpointName = configFromSPARQL["endpointName"];

    $(element).html("<div class='loader'><div></div><div></div><div></div></div>");

    sparqlAjax(url, {
        method: 'POST',
        data: { query: sparql },
        dataType: 'json',
    }).done(function (response, textStatus) {
        var simpleData = sparqlDataToSimpleData(response);

        var convertedData = convertDataTableData(simpleData.data, simpleData.columns);
        var columns = [];
        for (var i = 0; i < convertedData.columns.length; i++) {
            var column = {
                data: convertedData.columns[i],
                title: capitalizeFirstLetter(convertedData.columns[i]).replace(/_/g, "&nbsp;"),
                defaultContent: "",
            };
            columns.push(column);
        }

        if (convertedData.data.length <= 10) {
          paging = false;
        }

        $(element).html(''); // remove loader

        var table = $(element).DataTable({
            data: convertedData.data,
            columns: columns,
            lengthMenu: [[10, 25, 100, -1], [10, 25, 100, "All"]],
            ordering: true,
            order: [],
            paging: paging,
            sDom: sDom,
            scrollX: false,
        });

        $(element).append(
            '<caption><span style="float:left; font-size:smaller;"><a href="' + editURL +
                encodeURIComponent(sparql) +
                '">' + sparqlEndpointName + '</a></span>' +
                '<span style="float:right; font-size:smaller;"><a href="https://github.com/ad-freiburg/scholia/blob/qlever/scholia/app/templates/' +
                filename + '">' +
                filename.replace("_", ": ") +
                '</a></span></caption>'
        );
    });
}


// helper method to extract config information from the SPARQL files.
function extractConfig(sparql) {
    config = {};
    lines = sparql.split(/\r?\n/);
    lines.forEach(function(line, i) {
        line = line.replace(/ /g,'')
        if (line.startsWith("#sparql_endpoint=")) {
            // SPARQL endpoint against which this query should be executed
            var list = line.split("=")
            list.shift()
            config["url"] = list.join("=")
        } else if (line.startsWith("#sparql_endpoint_name=")) {
            // name of the SPARQL endpoint (to show up in the output)
            var list = line.split("=")
            list.shift()
            config["endpointName"] = list.join("=")
        } else if (line.startsWith("#sparql_editurl=")) {
            // URL pattern to give the SPARQL query in the endpoint editor
            var list = line.split("=")
            list.shift()
            config["editURL"] = list.join("=")
        } else if (line.startsWith("#sparql_embedurl=")) {
            // URL pattern for embeddable SPARQL endpoint results, e.g. for iframes
            var list = line.split("=")
            list.shift()
            config["embedURL"] = list.join("=")
        }
    });
    return config;
}


function sparqlToDataTable2(url, editURL, sparql, element, filename, options = {}) {
    // Options: paging=true
    if (!url) url = "https://query.wikidata.org/sparql";

    /* The edit URL needs a hashmark.  */
    if (!editURL) editURL = "https://query.wikidata.org/#";

    var paging = (typeof options.paging === 'undefined') ? true : options.paging;
    var sDom = (typeof options.sDom === 'undefined') ? 'lfrtip' : options.sDom;
    var sparqlEndpointName = (typeof options.sparqlEndpointName === 'undefined')
    ? window.jsConfig.sparqlEndpointName : options.sparqlEndpointName;

    // overwrite the central URLs of SPARQL specific URLs are found
    configFromSPARQL = extractConfig(sparql);
    if (configFromSPARQL["url"]) url = configFromSPARQL["url"];
    if (configFromSPARQL["editURL"]) editURL = configFromSPARQL["editURL"];
    if (configFromSPARQL["endpointName"]) sparqlEndpointName = configFromSPARQL["endpointName"];

    var url = url + "?query=" + encodeURIComponent(sparql) + '&format=json';

    const datatableFooter =
        '<caption><span style="float:left; font-size:smaller;"><a href="' + editURL +
        encodeURIComponent(sparql) + '">' + sparqlEndpointName + '</a></span>' +
        '<span style="float:right; font-size:smaller;"><a href="https://github.com/ad-freiburg/scholia/blob/qlever/scholia/app/templates/' +
        filename +
        '">' +
        filename.replace('_', ': ') +
        '</a></span></caption>';
    $(element).append(datatableFooter);

    const table = document.getElementById(element.slice(1));
    addReloadButton(table, makeRequest);

    makeRequest();

    function makeRequest() {
        if ($.fn.dataTable.isDataTable(element)) {
            // unnecessary to clear the data here but better UX to make it clear 
            // that we are reloading the data.
            $(element).DataTable().clear().draw();
        }

        const loaderID = element.slice(1) + '-loader';
        table.insertAdjacentHTML('beforebegin',
            "<div id='" +
                loaderID +
                "' class='loader'><div></div><div></div><div></div></div>"
        );

        
        sparqlAjax(url, { dataType: 'json' }).done(function (response) {
            var simpleData = sparqlDataToSimpleData(response);

            var convertedData = convertDataTableData(simpleData.data, simpleData.columns);
            var columns = [];
            if (convertedData.data.length > 0) {
                for (i = 0; i < convertedData.columns.length; i++) {
                    var column = {
                        data: convertedData.columns[i],
                        title: capitalizeFirstLetter(convertedData.columns[i]).replace(/_/g, "&nbsp;"),
                        defaultContent: "",
                    };
                    if (column['title'] == 'Count') {
                    // check that the count is not a link
                    if (convertedData.data[0]["count"][0] != "<") {
                        column['render'] = $.fn.dataTable.render.number(',', '.');
                    }
                    if (i == 0) {
                        column['className'] = 'dt-right';
                    }
                    } else if (
                    column['title'] == 'Score' ||
                    column['title'] == 'Distance' ||
                    /\Wper\W/.test(column['title'])
                    ) {
                    column['render'] = $.fn.dataTable.render.number(',', '.', 2);
                    }
                    columns.push(column);
                }

                if (convertedData.data.length <= 10) {
                    paging = false;
                }

                $("#" + loaderID).remove(); // remove loader
                // remove old content, like a 'time out' error message:
                tableElement = document.getElementById(element.slice(1))
                if (tableElement) tableElement.innerHTML = ''

                if ($.fn.dataTable.isDataTable(element)) {
                    $(element).DataTable().rows.add(convertedData.data).draw();
                } else {
                    $(element).DataTable({
                        data: convertedData.data,
                        columns: columns,
                        lengthMenu: [
                            [10, 25, 100, -1],
                            [10, 25, 100, 'All'],
                        ],
                        ordering: true,
                        order: [],
                        paging: paging,
                        sDom: sDom,
                        scrollX: false,
                        language: {
                            emptyTable: 'This query yielded no results. ',
                            sZeroRecords: 'This query yielded no results.',
                        },
                    });
                }
                $(element).append(datatableFooter);
            } else {
                $('#' + loaderID).remove(); // remove loader
                // remove old content, like a 'time out' error message:
                tableElement = document.getElementById(element.slice(1))
                if (tableElement) tableElement.innerHTML = ''

                if (!$.fn.dataTable.isDataTable(element)) {
                    $(element).DataTable({
                        data: [],
                        lengthChange: false,
                        searching: false,
                        paging: false,
                        ordering: true,
                        order: [],
                        sDom: sDom,
                        scrollX: false,
                        language: {
                            emptyTable: 'This query yielded no results. ',
                            sZeroRecords: 'This query yielded no results.',
                        },
                    });
                }
                $(element).append(datatableFooter);
            }
        }).fail(function (jqXHR, textStatus, errorThrown) {
            $('#' + loaderID).remove(); // remove loader
            let error_message = "";
            try {
                error_message = "Query failed: QLever exception: " + JSON.parse(jqXHR.responseText).exception;
            } catch (e) {
                if (jqXHR.status === 429) {
                    error_message = "Query failed: Too many requests (429)"
                } else {
                    error_message = "Query failed: " + textStatus + " " + errorThrown;
                }
            }
            $(element).prepend("<p style='color:red;'>" + escapeHTML(error_message) + "</p>");
            const reloadButton = document.getElementById(element.slice(1) + '-reload');
            reloadButton.classList.add('btn-secondary');
            reloadButton.classList.remove('btn-outline-secondary');
        });
    }
}


function sparqlToIframe2(url, editURL, embedURL, sparql, element, filename) {
    let $iframe = $(element);
    if (!url) url = "https://query.wikidata.org/sparql";

    /* The edit URL needs a hashmark.  */
    if (!editURL) editURL = "https://query.wikidata.org/#";

    if (!embedURL) embedURL = "https://query.wikidata.org/embed.html#";

    // overwrite the central URLs of SPARQL specific URLs are found
    configFromSPARQL = extractConfig(sparql);
    if (configFromSPARQL["url"]) url = configFromSPARQL["url"];
    if (configFromSPARQL["editURL"]) editURL = configFromSPARQL["editURL"];
    if (configFromSPARQL["embedURL"]) embedURL = configFromSPARQL["embedURL"];
    if (configFromSPARQL["endpointName"]) sparqlEndpointName = configFromSPARQL["endpointName"];

    const wikidata_sparql = url + "?query=" + encodeURIComponent(sparql);
    const wikidata_query = editURL + encodeURIComponent(sparql);
    var url = embedURL + encodeURIComponent(sparql);
    $iframe.attr('data-src', url);
    $iframe.attr('loading', 'lazy');

    // The check below and the embedded page each run the query, so do
    // neither before the panel becomes visible: off-screen panels and
    // panels in hidden tabs run no query until the visitor gets to them.
    let checked = false;
    const observer = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (!entry.isIntersecting || checked) return;
            checked = true;
            observer.unobserve($iframe[0]);
            checkAndLoad();
        });
    }, {
        root: null,
        rootMargin: '0px',
        threshold: 0.1 // Trigger when 10% of the element is visible
    });
    observer.observe($iframe[0]);

    // Check whether the query has results, and only then load the iframe
    function checkAndLoad() {
        sparqlAjax({
            url: wikidata_sparql,
            headers: { Accept: "application/sparql-results+xml" },
            success: function (data) {
                let $xml = $(data);
                let results = $xml.find('results');
                if (results.text().trim().length === 0) {
                    $iframe.parent().css("display", "none");
                    $iframe.parent().after('<hr><p>This query yielded no results. You can still try to find something by ' +
                        '<a href="' + wikidata_query + '" target="_blank">modifying it</a>.</p>');
                } else {
                    $iframe.attr('src', url);
                }
                $iframe.parent().after(
                    '<span style="float:right; font-size:smaller">' +
                        '<a href="https://github.com/ad-freiburg/scholia/blob/qlever/scholia/app/templates/' + filename + '">' +
                            filename.replace("_", ": ") +
                        '</a>' +
                    '</span>'
                );
            },
            error: function (jqXHR, textStatus, errorThrown) {
                console.error(filename + " iFrame query failed. " + textStatus + " " + errorThrown)
                // let the embedded page show the error
                $iframe.attr('src', url);
            },
        });
    }
}


function sparqlToMatrix2(endpointUrl, sparql, element, filename){
    window.onresize = resize(element);

    sparqlToResponse2(endpointUrl, sparql, function(response) {
        var data = response.results.bindings;

        var qToLabel = new Object();
        data.forEach(function(item, index) {
            qToLabel[item.topic.value.substring(31)] = item.topicLabel.value || item.topic.value.substring(31);
            qToLabel[item.work.value.substring(31)] = item.workLabel.value || item.work.value.substring(31);
        });
   
        var works = $.map(data, function(row) {
            return row.work.value.substring(31);
        });
        var topics = $.map(data, function(row) {
            return row.topic.value.substring(31);
        });
   
        // Sizes
        var margin = { top: 100, right: 0, bottom: 0, left: 0 },
            width = $(element)[0].clientWidth,
            axis_height = works.length * 12,
            full_height = axis_height + margin.top;
   
        var svg = d3
            .select(element)
            .append("svg")
            .attr("width", width)
            .attr("height", full_height)
            .append("g")
            .attr("transform", "translate(0, " + margin.top + ")");
   
        // X scales and axis
        var xScale = d3
            .scaleBand()
            .range([0, width])
            .domain(topics);
        svg
            .append("g")
            .call(
            d3
                .axisTop(xScale)
                .tickSize(0)
                .tickFormat(function(d) {
                return qToLabel[d];
                })
            )
            .selectAll("text")
            .style("text-anchor", "start")
            .attr("transform", "rotate(-65)");
   
        // Y scales and axis
        var yScale = d3
            .scaleBand()
            .range([0, axis_height])
            .domain(works);
   
        svg
            .append("g")
            .style("font-size", "16px")
            .style("text-anchor", "start")
            .style("opacity", 0.3)
            .call(
            d3
                .axisLeft(yScale)
                .tickSize(0)
                .tickFormat(function(d) {
                return qToLabel[d];
                })
            )
   
        // Move y-label slight to the right so the first letter is not cut
            .selectAll("text")
            .attr("x", 1);
   
        svg.selectAll("g .domain").remove();
   
        // Tooltip
        var tooltip = d3
            .select("body")
            .append("div")
            .style("opacity", 0)
            .attr("class", "tooltip")
            .style("background-color", "white")
            .style("border", "solid")
            .style("border-width", "2px")
            .style("padding", "10px")
            .style("font-size", "16px");
   
        var mouseover = function(d) {
            var html =
            "<a href='../work/" +
            d.work.value.substring(31) +
            "'>" +
            d.workLabel.value +
            "</a>" +
            "<br/>" +
            "<a href='../topic/" +
            d.topic.value.substring(31) +
            "'>" +
            d.topicLabel.value +
            "</a>";
   
            tooltip
            .html(html)
            .transition()
            .delay(0)
            .style("opacity", 1)
            .style("left", d3.event.pageX + "px")
            .style("top", d3.event.pageY + "px")
            .style("position", "absolute");
        };
        var inMouseOut = false;
        var mouseout = function(d) {
            tooltip
            .transition()
            .delay(2000)
            .duration(2000)
            .style("opacity", 0);
        };
   
        // Add elements in matrix
        svg
            .selectAll()
            .data(data, function(d) {
            return true;
            })
            .enter()
            .append("rect")
            .attr("x", function(d) {
            var xIndex = d.topic.value.substring(31);
            var xValue = xScale(xIndex);
            return xValue;
            })
            .attr("y", function(d) {
            var yValue = yScale(d.work.value.substring(31));
            return yValue;
            })
            .attr("width", xScale.bandwidth())
            .attr("height", yScale.bandwidth())
            .style("opacity", 0.5)
            .on("mouseover", mouseover)
            .on("mouseout", mouseout);
        });

        $(element).after(
            '<span style="float:right; font-size:smaller"><a href="https://github.com/fnielsen/scholia/blob/main/scholia/app/templates/' + filename + '">' +
            filename.replace("_", ": ") +
            '</a></span>');

}


function sparqlToPathWayPageViewer2(endpointUrl, sparql, filename){
    if (!endpointUrl) endpointUrl = "https://query.wikidata.org/sparql";
    // overwrite the central URLs of SPARQL specific URLs are found
    configFromSPARQL = extractConfig(sparql);
    if (configFromSPARQL["url"]) endpointUrl = configFromSPARQL["url"];

    $(document).ready(function() {
        // Hide optional sections until data values are confirmed and ready
        var organismSection = document.getElementById("Organism");
        organismSection.style.display = "none"; 
      
        var pathwayViewerSection = document.getElementById("pathway-viewer");
        pathwayViewerSection.style.display = "none"; 
      
        // Check for optional data values and then use them if available
        sparqlToResponse2(endpointUrl, sparql, function(response) {
          const simpleData = sparqlDataToSimpleData(response);
          const dataValues = simpleData.data[0];
          if ("pathwayDescription" in dataValues) {
            $("#description").text(dataValues.pathwayDescription);
          }
          if ("organism" in dataValues) {
            var organismScholia = dataValues.organism.replace("http://www.wikidata.org/entity/","https://scholia.toolforge.org/taxon/");
            $("#Organism").after('<a href="' + organismScholia + '">' +
                     escapeHTML(dataValues.organismLabel) +
                     '</a>'); 
            organismSection.style.display = "";
          }
          if ("wpid" in dataValues) {
            const pathwayViewerIFrameResults = $.find("#pathway-viewer > iframe");
            pathwayViewerIFrameResults.every(function(pathwayViewerIFrameResult) {
              pathwayViewerIFrameResult.setAttribute("src", `https://pathway-viewer.toolforge.org/?id=${dataValues.wpid}`);
            });
            pathwayViewerSection.style.display = "";
            $("#pathway-viewer").after(
                '<p>This diagram is showing WikiPathways <a href="https://www.wikipathways.org/instance/' + 
                dataValues.wpid + '">' + dataValues.wpid + 
                '</a> in an iframe with this <a href=' +
                '"https://pathway-viewer.toolforge.org/?id=' + 
                dataValues.wpid + 
                '">pathway-viewer running on Toolforge</a>.</p>' );
                       
          }
        });
      });
}


function sparqlToShortInchiKey2(url, editURL, sparql, key, element, filename) {
    var shortkey = key.substring(0,14);
    var new_sparql = sparql.replaceAll("_shortkey_", shortkey);
    sparqlToDataTable2(url, editURL, new_sparql, element, filename);
}


function addShortInchiKeyFilter(sparql, inchikeys) {
    // Replace the "# _shortkey_filter_" line with a filter on the first 14
    // characters of the InChIKeys. Without valid InChIKeys, the query stays
    // as it is.
    var shortkeys = inchikeys
        .filter((inchikey) => /^[A-Z]{14}-/.test(inchikey))
        .map((inchikey) => inchikey.substring(0, 14));
    if (shortkeys.length === 0 || shortkeys.length !== inchikeys.length) return sparql;
    var conditions = [...new Set(shortkeys)].map(
        (shortkey) => 'STRSTARTS(?InChIKey,"' + shortkey + '")');
    return sparql.replace(/# _shortkey_filter_.*/, 'FILTER (' + conditions.join(' || ') + ')');
}


function sparqlToDataTableShortInchiKey2(url, editURL, sparql, q, element, filename) {
    // Look up the InChIKeys of the chemical first, and add them to the query
    // as fixed text: QLever then reads only the matching InChIKeys, not all.
    var endpointUrl = extractConfig(sparql)["url"] || url || "https://query.wikidata.org/sparql";
    var inchikeyQuery = '# tool: scholia\n' +
        'SELECT ?inchikey WHERE { <http://www.wikidata.org/entity/' + q + '> ' +
        '<http://www.wikidata.org/prop/direct/P235> ?inchikey }';
    var settings = {
        headers: { Accept: 'application/sparql-results+json' },
        data: { query: inchikeyQuery },
        dataType: 'json',
    };

    sparqlAjax(endpointUrl, settings).then(
        (response) => response.results.bindings.map((binding) => binding.inchikey.value),
        // if the lookup fails, the query still works, only slower
        () => $.Deferred().resolve([])
    ).then((inchikeys) => {
        sparqlToDataTable2(url, editURL, addShortInchiKeyFilter(sparql, inchikeys), element, filename);
    });
}


function askQuery2(endpointUrl, panel, askQuery, callback) {
    if (!endpointUrl) endpointUrl = "https://query.wikidata.org/sparql";
    // overwrite the central URLs of SPARQL specific URLs are found
    configFromSPARQL = extractConfig(askQuery);
    if (configFromSPARQL["url"]) endpointUrl = configFromSPARQL["url"];

    var settings = {
       headers: { Accept: 'application/sparql-results+json' },
       data: { query: askQuery },
     };

     sparqlAjax(endpointUrl, settings).then((data) => {
        if (data.boolean) {
            // unhide panels
            document.getElementById(panel).classList.remove("d-none");
            callback();
        } else {
            // hide from table of contents
            var headings = document.querySelectorAll("#" + panel + " h2, #" + panel + " h3");
            for (var elem of headings) {
                document.querySelector("li a[href='#" + elem.id + "']").parentElement.classList.add("d-none");
            }
        }
     }).fail(function (jqXHR, textStatus, errorThrown) {
        // hide from table of contents
        var headings = document.querySelectorAll("#" + panel + " h2, #" + panel + " h3");
        for (var elem of headings) {
            document.querySelector("li a[href='#" + elem.id + "']").parentElement.classList.add("d-none");
        }
        console.error("Ask query failed. " + textStatus + " " + errorThrown)
     });
}
