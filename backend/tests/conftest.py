"""Test bootstrap for RepoRevive.

This module is imported by pytest before any test module, which lets us point
``DATA_DIR`` at a throwaway directory *before* ``app.config`` / ``storage`` are
imported. Tests therefore never read or write the developer's ``backend/data``
directory, and a clean CI checkout works without any pre-existing database.

Both persistence layers are initialised up front:

* ``app.database`` (SQLAlchemy) is used by the v1 API.
* ``storage`` (sqlite) is used by the legacy ``main.py`` compatibility app.
"""

import asyncio
import os
import shutil
import tempfile

import pytest

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="reporevive-tests-")
os.environ["DATA_DIR"] = _TEST_DATA_DIR

# Import after DATA_DIR is set so the engines/settings bind to the temp dir.
# Importing the models registers every table on Base.metadata before init_db().
import app.models  # noqa: E402
from app.database import init_db  # noqa: E402
import storage  # noqa: E402

asyncio.run(init_db())
storage.init()


@pytest.fixture(scope="session", autouse=True)
def _isolated_data_dir():
    """Remove the temporary data directory when the test session ends."""
    yield
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)
