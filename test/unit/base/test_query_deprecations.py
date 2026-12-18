import pytest

from sqlalchemy_exasol import queries
from sqlalchemy_exasol.base import EXADialect
from sqlalchemy_exasol.warnings import SqlaExasolDeprecationWarning


@pytest.mark.parametrize(
    "method,constant",
    [
        ("get_column_sql_query_str", "GET_COLUMNS"),
        ("get_column_comments_sql_query_str", "GET_COLUMN_COMMENTS"),
        ("get_table_comments_sql_query_str", "GET_TABLE_COMMENT"),
    ],
)
def test_moved_query_method_warns_and_returns_the_query(method, constant):
    with pytest.warns(SqlaExasolDeprecationWarning, match=f"queries.{constant}"):
        query = getattr(EXADialect, method)()

    assert query == getattr(queries, constant)
