import pytest

from cardinal.infra.sqlite.connection import connect, migrate
from cardinal.infra.sqlite.repository import SqliteContactRepository


@pytest.fixture
def conn():
    c = connect(":memory:")
    migrate(c)
    return c


@pytest.fixture
def repo(conn):
    return SqliteContactRepository(conn)