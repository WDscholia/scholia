"""Test that the tests of each online service are run on GitHub."""

from pathlib import Path

from conftest import DOCTEST_SERVICES

WORKFLOW = Path(__file__).parents[1] / '.github' / 'workflows' / 'main.yml'


def test_each_service_has_a_job():
    """Test that the workflow lists all online services."""
    lines = [line.strip() for line in WORKFLOW.read_text().splitlines()]
    missing = [name for name in DOCTEST_SERVICES if f'- {name}' not in lines]
    assert missing == []
