import pytest

from .fake_server import start


@pytest.fixture(scope="session")
def url():
    # One fake server for the whole test run: Inspect reuses its HTTP client per model name
    # within a process, so a second server on another port would leave requests hanging.
    srv, base = start()
    yield base
    srv.shutdown()
