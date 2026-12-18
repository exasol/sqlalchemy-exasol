from typing import TypedDict

# Normalized schema name
SchemaKey = str


class ReflectedSchemaComment(TypedDict):
    """Dictionary representing the reflected comment of a schema, set with
    ``COMMENT ON SCHEMA``.

    The :class:`.ReflectedSchemaComment` structure is returned by the
    :meth:`.EXADialect.get_schema_comment` method.
    """

    text: str | None
