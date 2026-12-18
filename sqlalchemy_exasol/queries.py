import textwrap

GET_COLUMNS = textwrap.dedent("""
    SELECT
      column_name,
      column_type,
      column_maxsize,
      column_num_prec,
      column_num_scale,
      column_is_nullable,
      column_default,
      column_identity,
      column_is_distribution_key
    FROM SYS.EXA_ALL_COLUMNS
    WHERE column_object_type IN ('TABLE', 'VIEW')
      AND column_schema = {schema}
      AND column_table = {table}
    ORDER BY column_ordinal_position
    """)

GET_COLUMN_COMMENTS = textwrap.dedent("""
    SELECT
      column_schema AS "schema",
      column_table AS "table_name",
      column_name AS "column_name",
      column_comment AS "comment"
    FROM SYS.EXA_ALL_COLUMNS
    WHERE column_schema = :schema
      AND column_table = :table_name
    """)

GET_SCHEMA_COMMENTS = textwrap.dedent("""
    SELECT
      schema_name AS "schema",
      schema_comment AS "text"
    FROM SYS.EXA_ALL_SCHEMAS
    """)

GET_SCHEMA_COMMENT = GET_SCHEMA_COMMENTS + "WHERE schema_name = :schema"

GET_TABLE_COMMENT = textwrap.dedent("""
    SELECT
      root_name AS "schema",
      object_name AS "table_name",
      object_comment AS "text"
    FROM SYS.EXA_ALL_OBJECTS
    WHERE object_type IN ('TABLE', 'VIEW')
      AND root_name = :schema
      AND object_name = :table_name
    """)
