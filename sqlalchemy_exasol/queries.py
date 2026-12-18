import textwrap

GET_SCHEMA_COMMENTS = textwrap.dedent("""
    SELECT
      schema_name AS "schema",
      schema_comment AS "text"
    FROM SYS.EXA_ALL_SCHEMAS
    """)

GET_SCHEMA_COMMENT = GET_SCHEMA_COMMENTS + "WHERE schema_name = :schema"
