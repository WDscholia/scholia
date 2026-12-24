"""Test scholia arxiv module."""


import pytest

from scholia.arxiv import get_metadata

pytestmark = pytest.mark.service('arxiv')


def test_get_metadata():
    """Text for querying arxiv and metadata extration."""
    metadata = get_metadata('1503.00759')
    assert metadata['title'] == ('A Review of Relational Machine Learning for '
                                 'Knowledge Graphs')
    assert metadata['date'] == '2015-03-02'
    assert metadata['doi'] == '10.1109/JPROC.2015.2483592'

    metadata = get_metadata('1803.04349')
    assert metadata['date'] == '2018-03-05'
    assert metadata['full_text_url'] == "https://arxiv.org/pdf/1803.04349.pdf"

    metadata = get_metadata('1710.04099')
    assert metadata['date'] == '2017-10-11'
