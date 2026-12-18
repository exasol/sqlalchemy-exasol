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


@pytest.mark.parametrize(
    "method,constant",
    [
        ("get_column_sql_query_str", "GET_COLUMNS"),
        ("get_column_comments_sql_query_str", "GET_COLUMN_COMMENTS"),
        ("get_table_comments_sql_query_str", "GET_TABLE_COMMENT"),
    ],
)
def test_overridden_query_method_is_used_and_warns(method, constant):
    class Custom(EXADialect):
        pass

    setattr(Custom, method, lambda self: "CUSTOM")

    with pytest.warns(SqlaExasolDeprecationWarning, match="Overriding"):
        assert Custom()._resolve_query(method, constant) == "CUSTOM"


@pytest.mark.parametrize(
    "method,constant",
    [
        ("get_column_sql_query_str", "GET_COLUMNS"),
        ("get_column_comments_sql_query_str", "GET_COLUMN_COMMENTS"),
        ("get_table_comments_sql_query_str", "GET_TABLE_COMMENT"),
    ],
)
def test_non_overridden_query_method_uses_constant_without_warning(method, constant):
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert EXADialect()._resolve_query(method, constant) == getattr(
            queries, constant
        )
