# 7.3.0 - 2026-12-18

## Summary

In this minor release, we added access to schema comments via `get_schema_comment` and `get_multi_schema_comment`.

The following static methods of `EXADialect` are deprecated, as there queries were moved into `sqlalchemy_exasol.queries`:

* `get_column_sql_query_str`, now `queries.GET_COLUMNS`
* `get_column_comments_sql_query_str`, now `queries.GET_COLUMN_COMMENTS`
* `get_table_comments_sql_query_str`, now `queries.GET_TABLE_COMMENT`

## Features

* #861: Added access to schema comments

## Refactoring

* #861: Moved the SQL queries of `get_column_sql_query_str`, `get_column_comments_sql_query_str` and `get_table_comments_sql_query_str` into `sqlalchemy_exasol.queries`. The static methods remain but are deprecated.
