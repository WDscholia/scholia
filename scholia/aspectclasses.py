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
    # Before 'chemical', as some isotopes are also modelled as a chemical. Each
    # element has its own class, a subclass of isotope (Q25276).
    ('isotope', [
        'Q108883098',  # radioisotope
        'Q878130',  # stable isotope
        'Q12525553',  # isotope of neutronium
        'Q466603',  # isotope of hydrogen
        'Q466960',  # isotope of helium
        'Q468718',  # isotope of lithium
        'Q463820',  # isotope of beryllium
        'Q464352',  # isotope of boron
        'Q471790',  # isotope of carbon
        'Q470479',  # nitrogen isotope
        'Q785643',  # isotope of oxygen
        'Q1193125',  # isotope of fluorine
        'Q470437',  # isotope of neon
        'Q470561',  # isotope of sodium
        'Q468882',  # isotope of magnesium
        'Q784823',  # isotope of aluminium
        'Q471670',  # isotope of silicon
        'Q32385',  # isotope of phosphorus
        'Q468081',  # isotope of sulfur
        'Q467791',  # isotope of chlorine
        'Q776396',  # isotope of argon
        'Q468008',  # isotope of potassium
        'Q382952',  # isotope of calcium
        'Q255478',  # isotope of scandium
        'Q472211',  # isotope of titanium
        'Q477795',  # isotope of vanadium
        'Q221276',  # isotope of chromium
        'Q469670',  # isotope of manganese
        'Q1201493',  # isotope of iron
        'Q1372202',  # isotope of cobalt
        'Q727373',  # isotope of nickel
        'Q2529274',  # isotope of copper
        'Q2991378',  # isotope of zinc
        'Q2187969',  # isotope of gallium
        'Q2288723',  # isotope of germanium
        'Q2522813',  # isotope of arsenic
        'Q2044538',  # isotope of selenium
        'Q2220795',  # isotope of bromine
        'Q1373439',  # isotope of krypton
        'Q1321050',  # isotope of rubidium
        'Q1325627',  # isotope of strontium
        'Q1190172',  # isotope of yttrium
        'Q1190176',  # isotope of zirconium
        'Q1190183',  # isotope of niobium
        'Q469900',  # isotope of molybdenum
        'Q225056',  # isotope of technetium
        'Q1374122',  # isotope of ruthenium
        'Q1320863',  # isotope of rhodium
        'Q1374075',  # isotope of palladium
        'Q1373385',  # isotope of silver
        'Q1321542',  # isotope of cadmium
        'Q785466',  # isotope of indium
        'Q687521',  # isotope of tin
        'Q736812',  # isotope of antimony
        'Q1190435',  # isotope of tellurium
        'Q1208453',  # isotope of iodine
        'Q606986',  # isotope of xenon
        'Q24638',  # isotope of caesium
        'Q2555200',  # isotope of barium
        'Q559290',  # isotope of lanthanum
        'Q1377841',  # isotope of cerium
        'Q549728',  # isotope of praseodymium
        'Q549744',  # isotope of neodymium
        'Q550394',  # isotope of promethium
        'Q549767',  # isotope of samarium
        'Q549792',  # isotope of europium
        'Q549805',  # isotope of gadolinium
        'Q558892',  # isotope of terbium
        'Q558574',  # isotope of dysprosium
        'Q466737',  # isotope of holmium
        'Q618198',  # isotope of erbium
        'Q618193',  # isotope of thulium
        'Q618142',  # isotope of ytterbium
        'Q618200',  # isotope of lutetium
        'Q466147',  # isotope of hafnium
        'Q2500708',  # isotope of tantalum
        'Q549775',  # isotope of tungsten
        'Q28232',  # isotope of rhenium
        'Q1190207',  # isotope of osmium
        'Q19529',  # isotope of iridium
        'Q19475',  # isotope of platinum
        'Q1330776',  # isotope of gold
        'Q1321353',  # isotope of mercury
        'Q28223',  # isotope of thallium
        'Q1372384',  # isotope of lead
        'Q1372372',  # isotope of bismuth
        'Q1828459',  # isotope of polonium
        'Q2217740',  # isotope of astatine
        'Q2334543',  # isotope of radon
        'Q2352365',  # isotope of francium
        'Q377262',  # isotope of radium
        'Q2417724',  # isotope of actinium
        'Q1895097',  # isotope of thorium
        'Q2498986',  # isotope of protactinium
        'Q1369686',  # isotope of uranium
        'Q2393673',  # isotope of neptunium
        'Q2348563',  # isotope of plutonium
        'Q784903',  # isotope of americium
        'Q468340',  # isotope of curium
        'Q221118',  # isotope of berkelium
        'Q1088652',  # isotope of californium
        'Q785082',  # isotope of einsteinium
        'Q465498',  # isotope of fermium
        'Q469744',  # isotope of mendelevium
        'Q470491',  # isotope of nobelium
        'Q468409',  # isotope of lawrencium
        'Q2319551',  # isotope of rutherfordium
        'Q465048',  # isotope of dubnium
        'Q471616',  # isotope of seaborgium
        'Q464031',  # isotope of bohrium
        'Q466374',  # isotope of hassium
        'Q469738',  # isotope of meitnerium
        'Q385457',  # isotope of darmstadtium
        'Q471223',  # isotope of roentgenium
        'Q467868',  # isotope of copernicium
        'Q630055',  # isotope of nihonium
        'Q465625',  # isotope of flerovium
        'Q785632',  # isotope of moscovium
        'Q468595',  # isotope of livermorium
        'Q785635',  # isotope of tennessine
        'Q1073467',  # isotope of oganesson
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
