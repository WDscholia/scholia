"""Configuration of pytest, for both the tests and the doctests."""

import pytest

from scholia.query import set_retries

# The tests query live services, where a rate limit should not fail a test
TEST_RETRIES = 5


@pytest.fixture(autouse=True)
def retries():
    """Set the number of retries before each test.

    This is done for each test, as `create_app` sets it to that of the web app.
    """
    set_retries(TEST_RETRIES)
