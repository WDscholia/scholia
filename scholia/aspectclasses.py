"""Map Wikidata classes to Scholia aspects.

Scholia decides which aspect fits a Wikidata item by looking at the
item's 'instance of' (P31) values. :data:`ASPECT_CLASSES` lists, for each
aspect, the classes that lead to it. The list is ordered: when an item has
classes of several aspects, the aspect listed first wins. Anything else
gets the 'topic' aspect.

The same list is used by :func:`classes_to_aspect`, for a single item, and
by :mod:`scholia.aspectcache`, which looks up all items of these classes
at once.

The aspect names are those of the Flask endpoints, ``show_<aspect>``, so
they use underscores, e.g. 'clinical_trial'. An aspect can appear more
than once, with a different priority for each group of classes.

"""

#: Ordered list of (aspect, classes) pairs; the first match wins.
ASPECT_CLASSES = [
    ('author', [
        'Q5',  # human
    ]),
    ('clinical_trial', [
        'Q30612',  # clinical trial
    ]),
    ('series', [
        'Q277759',  # book series
        'Q2217301',  # serial (publication series)
        'Q27785883',  # conference proceedings series
    ]),
    ('venue', [
        'Q41298',  # magazine
        'Q737498',  # academic journal
        'Q5633421',  # scientific journal
        'Q1143604',  # proceedings
    ]),
    ('sponsor', [
        'Q157031',  # foundation
        'Q10498148',  # research council
    ]),
    ('publisher', [
        'Q479716',  # book publisher
        'Q2085381',  # publisher
        'Q1320047',  # university publisher
    ]),
    ('protein', [
        'Q8054',  # protein
    ]),
    ('project', [
        'Q170584',  # project
        'Q1298668',  # research project
    ]),
    ('gene', [
        'Q7187',  # gene
    ]),
    ('work', [
        'Q571',  # book
        'Q49848',  # document
        'Q187685',  # doctoral thesis
        'Q191067',  # article
        'Q815382',  # meta-analysis
        'Q871232',  # editorial
        'Q253623',  # patent
        'Q580922',  # preprint
        'Q685935',  # trade magazine
        'Q947859',  # research proposal
        'Q1266946',  # thesis
        'Q1778788',  # cohort study
        'Q1907875',  # master's thesis
        'Q1980247',  # chapter
        'Q3331189',  # edition
        'Q4119870',  # academic writing
        'Q5707594',  # news article
        'Q10870555',  # report
        'Q10885494',  # scientific conference paper
        'Q13442814',  # scholarly article
        'Q7318358',  # review article
        'Q15621286',  # intellectual work
        'Q17928402',  # blog post
        'Q21481766',  # academic chapter
        'Q23927052',  # conference article
        'Q30070590',  # magazine article
        'Q43305660',  # United States patent
        'Q45182324',  # retracted article
        'Q47461344',  # written work
        'Q54670950',  # conference poster
        'Q56119332',  # tweet
        'Q58632367',  # conference abstract
        'Q64548048',  # environmental impact assessment report
        'Q110716513',  # scholarly letter/reply
    ]),
    ('award', [
        'Q7191',  # Nobel prize
        'Q193622',  # order
        'Q230788',  # grant
        'Q378427',  # litarary award
        'Q618779',  # award
        'Q1364556',  # music award
        'Q1407225',  # television award
        'Q1709894',  # journalism award
        'Q1792571',  # art prize
        'Q1829324',  # architecture award
        'Q4220917',  # film award
        'Q11448906',  # science prize
        'Q15383322',  # culture award
    ]),
    ('organization', [
        'Q3918',  # university
        'Q31855',  # research institute
        'Q38723',  # higher education institution
        'Q162633',  # academy
        'Q414147',  # academy of sciences
        'Q484652',  # international organization
        'Q748019',  # scientific society
        'Q875538',  # public university
        'Q902104',  # private university
        'Q955824',  # learned society
        'Q1371037',  # technical university
        'Q2467461',  # university department
        'Q3354859',  # collegiate university
        'Q4358176',  # council
        'Q7315155',  # research center
        'Q15936437',  # research university
        'Q23002054',  # "private not-for-profit educational"
        'Q29300714',  # international association
    ]),
    ('event_series', [
        'Q15275719',  # recurrent event
        'Q15900647',  # conference series
        'Q47258130',  # scientific conference series
        'Q47459256',  # academic workshop series
    ]),
    ('event', [
        'Q1543677',  # online conference
        'Q1656682',  # event
        'Q27968055',  # recurrent event edition (event in a series)
        'Q52260246',  # scientific event
        'Q98381855',  # online scholar conference
        'Q98381912',  # online scholarly workshop
        'Q112748789',  # hybrid scholarly conference
    ]),
    ('disease', [
        'Q12136',  # disease
        'Q389735',  # cardiovascular system disease
        'Q18965518',  # artery disease
    ]),
    ('chemical', [
        'Q11173',  # chemical compound
        'Q36496',  # ion
        'Q79529',  # chemical substance
        'Q407595',  # metabolite
        'Q2393187',  # molecular entity
        'Q113145171',  # type of a chemical entity
    ]),
    ('chemical_element', [
        'Q11344',  # chemical element
    ]),
    ('chemical_class', [
        'Q15711994',  # group of isomeric compounds
        'Q17339814',  # group or class of chemical substances
        'Q47154513',  # structural class of chemical entities
        'Q55499636',  # pharmacological class of chemical compounds
        'Q55640599',  # group of ions
        'Q55662456',  # group of ortho, meta, para isomers
        'Q55662548',  # pair of cis-trans isomers
        'Q55662747',  # pair of enantiomers
        'Q55663030',  # pair of enantiomeric ions
        'Q56256086',  # group of chemical compounds
        'Q56256173',  # class of chemical compounds with similar
        #   applications or functions
        'Q59199015',  # group of stereoisomers
    ]),
    ('ontology', [
        'Q324254',  # ontology
        'Q1437388',  # formal ontology
        'Q1925081',  # meta-modeling
        'Q3882785',  # upper ontology
        'Q6546616',  # lightweight ontology
        'Q6822257',  # Meta-ontology
        'Q7247296',  # process ontology
        'Q7554009',  # soft ontology
        'Q7977959',  # weak ontology
        'Q56316737',  # domain ontology
        'Q56316739',  # task ontology
        'Q56316745',  # application ontology
        'Q62210692',  # OWL ontology
        'Q81314568',  # OBO Foundry ontology
        'Q96626931',  # disaster ontology
        'Q105846678',  # unit ontology
        'Q113006088',  # orphaned ontology
        'Q113006099',  # inactive ontology
    ]),
    ('pathway', [
        'Q2996394',  # biological process (Reactome pathway)
        'Q4915012',  # biological pathway
    ]),
    ('taxon', [
        'Q16521',  # taxon
    ]),
    ('dataset', [
        'Q1172284',  # data set
    ]),
    ('event', [
        'Q46855',  # hackathon
        'Q625994',  # conference
        'Q2020153',  # scientific conference
        'Q40444998',  # academic workshop
    ]),
    ('software', [
        'Q341',  # free software
        'Q7397',  # software
        'Q1639024',  # mathematical software
        'Q21127166',  # Java software library
        'Q21129801',  # natural language processing toolkit
        'Q24529812',  # statistical package
    ]),
    ('use', [
        'Q22811662',  # image database
    ]),
    ('complex', [
        'Q420927',  # protein complex
        'Q22325163',  # macromolecular complex
    ]),
    ('podcast', [
        'Q24634210',  # podcast
    ]),
    ('podcast_season', [
        'Q69154911',  # podcast season
    ]),
    ('podcast_episode', [
        'Q61855877',  # podcast episode
    ]),
    ('wikiproject', [
        'Q16695773',  # wikiproject
    ]),

]

#: Aspect for items that match none of the classes in ASPECT_CLASSES.
DEFAULT_ASPECT = 'topic'


def classes_to_aspect(classes):
    """Suggest an aspect for a set of classes.

    Parameters
    ----------
    classes : list or set or str
        Wikidata identifiers for classes for an entity

    Returns
    -------
    aspect : str
        Scholia aspect appropriate for an entity

    Examples
    --------
    >>> classes_to_aspect(['Q5'])
    'author'
    >>> classes_to_aspect(['Q13442814', 'Q5'])
    'author'
    >>> classes_to_aspect(['Q42'])
    'topic'

    """
    classes = set(classes)
    for aspect, aspect_classes in ASPECT_CLASSES:
        if classes.intersection(aspect_classes):
            return aspect
    return DEFAULT_ASPECT
