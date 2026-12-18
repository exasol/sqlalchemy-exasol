"""Support for the Exasol database.

Auto Increment Behavior
-----------------------

``IDENTITY`` columns are supported by using SQLAlchemy
``schema.Sequence()`` objects. Example:

    from sqlalchemy import Table, Integer, String, Sequence, Column

    Table('test', metadata,
           Column('id', Integer,
                  Sequence('blah',1000), primary_key=True),
           Column('name', String(20))
         ).create(some_engine)

will yield::

   CREATE TABLE test (
     id INTEGER IDENTITY 1000,
     name VARCHAR(20) NULL,
     PRIMARY KEY(id)
     )

Note that the ``start`` value for sequences is optional and will default to 1.
The start value of a sequence cannot be retrieved when reflecting a Table
object.
The autoincrement flag for Column Objects is not supported by exadialect.

Identifier Casing
-----------------

Exasol mimics the behavior of Oracle. Thus, for this dialect implementation
the Oracle dialect was taken as a reference.
In Exasol, the data dictionary represents all case-insensitive identifier names
using UPPERCASE text.SQLAlchemy on the other hand considers an all-lower case
identifiers to be case-insensitive. The Oracle dialect converts identifier to
and from those two formats during schema level communication, such as reflection
of tables and indexes.

It is recommended to work with all lowercase identifiers on the SQLAlchemy side.
These are treated as case-insensitive identifiers by SQLAlchemy. The Exasol
dialect takes care of converting them to the internal case-insensitive
representation (all uppercase).

"""

import logging
import re
import warnings
from collections import (
    defaultdict,
    namedtuple,
)
from collections.abc import MutableMapping
from contextlib import closing
from typing import Any

import sqlalchemy.exc
from pyexasol.exceptions import (
    ExaCommunicationError,
    ExaConcurrencyError,
    ExaConnectionError,
    ExaError,
    ExaQueryError,
)
from sqlalchemy import (
    Connection,
    event,
)
from sqlalchemy import exc as sa_exc
from sqlalchemy import (
    schema,
    sql,
)
from sqlalchemy import types as sqltypes
from sqlalchemy import (
    util,
)
from sqlalchemy.engine import (
    default,
    reflection,
)
from sqlalchemy.engine.interfaces import (
    ReflectedColumn,
    ReflectedTableComment,
)
from sqlalchemy.schema import (
    AddConstraint,
    ForeignKeyConstraint,
)
from sqlalchemy.sql import compiler
from sqlalchemy.sql.elements import quoted_name
from sqlalchemy.sql.type_api import TypeEngine

from sqlalchemy_exasol import queries
from sqlalchemy_exasol.exceptions import NoSuchSchemaError
from sqlalchemy_exasol.interfaces import (
    ReflectedSchemaComment,
    SchemaKey,
)
from sqlalchemy_exasol.types import (
    EXATimestring,
)
from sqlalchemy_exasol.warnings import SqlaExasolDeprecationWarning

from .constraints import DistributeByConstraint

logger = logging.getLogger("sqlalchemy_exasol")

ColumnMetadata = namedtuple(
    "ColumnMetadata",
    [
        "colname",
        "coltype",
        "length",
        "precision",
        "scale",
        "nullable",
        "default",
        "identity",
        "is_distribution_key",
    ],
)

AUTOCOMMIT_REGEXP = re.compile(
    r"\s*(?:UPDATE|INSERT|CREATE|DELETE|DROP|ALTER|TRUNCATE|MERGE)", re.I | re.UNICODE
)

RESERVED_WORDS = {
    "absolute",
    "action",
    "add",
    "after",
    "all",
    "allocate",
    "alter",
    "and",
    "any",
    "append",
    "are",
    "array",
    "as",
    "asc",
    "asensitive",
    "assertion",
    "at",
    "attribute",
    "authid",
    "authorization",
    "before",
    "begin",
    "between",
    "bigint",
    "binary",
    "bit",
    "blob",
    "blocked",
    "bool",
    "boolean",
    "both",
    "by",
    "byte",
    "call",
    "called",
    "cardinality",
    "cascade",
    "cascaded",
    "case",
    "casespecific",
    "cast",
    "catalog",
    "chain",
    "char",
    "character",
    "character_set_catalog",
    "character_set_name",
    "character_set_schema",
    "characteristics",
    "check",
    "checked",
    "clob",
    "close",
    "coalesce",
    "collate",
    "collation",
    "collation_catalog",
    "collation_name",
    "collation_schema",
    "column",
    "commit",
    "condition",
    "connect_by_iscycle",
    "connect_by_isleaf",
    "connect_by_root",
    "connection",
    "constant",
    "constraint",
    "constraint_state_default",
    "constraints",
    "constructor",
    "contains",
    "continue",
    "control",
    "convert",
    "corresponding",
    "create",
    "cs",
    "csv",
    "cube",
    "current",
    "current_date",
    "current_path",
    "current_role",
    "current_schema",
    "current_session",
    "current_statement",
    "current_time",
    "current_timestamp",
    "current_user",
    "cursor",
    "cycle",
    "data",
    "datalink",
    "date",
    "datetime_interval_code",
    "datetime_interval_precision",
    "day",
    "dbtimezone",
    "deallocate",
    "dec",
    "decimal",
    "declare",
    "default",
    "default_like_escape_character",
    "deferrable",
    "deferred",
    "defined",
    "definer",
    "delete",
    "deref",
    "derived",
    "desc",
    "describe",
    "descriptor",
    "deterministic",
    "disable",
    "disabled",
    "disconnect",
    "dispatch",
    "distinct",
    "dlurlcomplete",
    "dlurlpath",
    "dlurlpathonly",
    "dlurlscheme",
    "dlurlserver",
    "dlvalue",
    "do",
    "domain",
    "double",
    "drop",
    "dynamic",
    "dynamic_function",
    "dynamic_function_code",
    "each",
    "else",
    "elseif",
    "elsif",
    "emits",
    "enable",
    "enabled",
    "end",
    "end-exec",
    "enforce",
    "equals",
    "errors",
    "escape",
    "except",
    "exception",
    "exec",
    "execute",
    "exists",
    "exit",
    "export",
    "external",
    "extract",
    "false",
    "fbv",
    "fetch",
    "file",
    "final",
    "first",
    "float",
    "following",
    "for",
    "forall",
    "force",
    "format",
    "found",
    "free",
    "from",
    "fs",
    "full",
    "function",
    "general",
    "generated",
    "geometry",
    "get",
    "global",
    "go",
    "goto",
    "grant",
    "granted",
    "group",
    "groups",
    "group_concat",
    "grouping",
    "having",
    "high",
    "hold",
    "hour",
    "identity",
    "if",
    "ifnull",
    "immediate",
    "implementation",
    "import",
    "in",
    "index",
    "indicator",
    "inner",
    "inout",
    "input",
    "insensitive",
    "insert",
    "instance",
    "instantiable",
    "int",
    "integer",
    "integrity",
    "intersect",
    "interval",
    "into",
    "inverse",
    "invoker",
    "is",
    "iterate",
    "join",
    "key_member",
    "key_type",
    "large",
    "last",
    "lateral",
    "ldap",
    "leading",
    "leave",
    "left",
    "level",
    "like",
    "limit",
    "listagg",
    "local",
    "localtime",
    "localtimestamp",
    "locator",
    "log",
    "longvarchar",
    "loop",
    "low",
    "map",
    "match",
    "matched",
    "merge",
    "method",
    "minus",
    "minute",
    "mod",
    "modifies",
    "modify",
    "module",
    "month",
    "names",
    "national",
    "natural",
    "nchar",
    "nclob",
    "new",
    "next",
    "nls_date_format",
    "nls_date_language",
    "nls_first_day_of_week",
    "nls_numeric_characters",
    "nls_timestamp_format",
    "no",
    "nocycle",
    "nologging",
    "none",
    "not",
    "null",
    "nullif",
    "number",
    "numeric",
    "nvarchar",
    "nvarchar2",
    "object",
    "of",
    "off",
    "old",
    "on",
    "only",
    "open",
    "option",
    "options",
    "or",
    "order",
    "ordering",
    "ordinality",
    "others",
    "out",
    "outer",
    "output",
    "over",
    "overlaps",
    "overlay",
    "overriding",
    "pad",
    "parallel_enable",
    "parameter",
    "parameter_specific_catalog",
    "parameter_specific_name",
    "parameter_specific_schema",
    "partial",
    "path",
    "permission",
    "placing",
    "plus",
    "position",
    "preceding",
    "preferring",
    "prepare",
    "preserve",
    "prior",
    "privileges",
    "procedure",
    "profile",
    "random",
    "range",
    "read",
    "reads",
    "real",
    "recovery",
    "recursive",
    "ref",
    "references",
    "referencing",
    "refresh",
    "regexp_like",
    "relative",
    "release",
    "rename",
    "repeat",
    "replace",
    "restore",
    "restrict",
    "result",
    "return",
    "returned_length",
    "returned_octet_length",
    "returns",
    "revoke",
    "right",
    "rollback",
    "rollup",
    "routine",
    "row",
    "rows",
    "rowtype",
    "savepoint",
    "schema",
    "scope",
    "script",
    "scroll",
    "search",
    "second",
    "section",
    "security",
    "select",
    "selective",
    "self",
    "sensitive",
    "separator",
    "sequence",
    "session",
    "session_user",
    "sessiontimezone",
    "set",
    "sets",
    "shortint",
    "similar",
    "smallint",
    "some",
    "source",
    "space",
    "specific",
    "specifictype",
    "sql",
    "sql_bigint",
    "sql_bit",
    "sql_char",
    "sql_date",
    "sql_decimal",
    "sql_double",
    "sql_float",
    "sql_integer",
    "sql_longvarchar",
    "sql_numeric",
    "sql_preprocessor_script",
    "sql_real",
    "sql_smallint",
    "sql_timestamp",
    "sql_tinyint",
    "sql_type_date",
    "sql_type_timestamp",
    "sql_varchar",
    "sqlexception",
    "sqlstate",
    "sqlwarning",
    "start",
    "state",
    "statement",
    "static",
    "structure",
    "style",
    "substring",
    "subtype",
    "sysdate",
    "system",
    "system_user",
    "systimestamp",
    "table",
    "temporary",
    "text",
    "then",
    "time",
    "timestamp",
    "timezone_hour",
    "timezone_minute",
    "tinyint",
    "to",
    "trailing",
    "transaction",
    "transform",
    "transforms",
    "translation",
    "treat",
    "trigger",
    "trim",
    "true",
    "truncate",
    "under",
    "union",
    "unique",
    "unknown",
    "unlink",
    "unnest",
    "until",
    "update",
    "usage",
    "user",
    "using",
    "value",
    "values",
    "varchar",
    "varchar2",
    "varray",
    "verify",
    "view",
    "when",
    "whenever",
    "where",
    "while",
    "window",
    "with",
    "within",
    "without",
    "work",
    "year",
    "yes",
    "zone",
}

colspecs: MutableMapping[type[TypeEngine[Any]], type[TypeEngine[Any]]] = {}

ischema_names = {
    "BOOLEAN": sqltypes.BOOLEAN,
    "CHAR": sqltypes.CHAR,
    "CLOB": sqltypes.TEXT,
    "DATE": sqltypes.DATE,
    "DECIMAL": sqltypes.DECIMAL,
    "DOUBLE": sqltypes.FLOAT,
    # Exasol maps DOUBLE, DOUBLE PRECISION, FLOAT to DOUBLE PRECISION
    # internally but returns 'DOUBLE' as type when asking the DB catalog
    # INTERVAL DAY [(p)] TO SECOND [(fp)] TODO: missing support for EXA Datatype, check Oracle Engine
    # INTERVAL YEAR[(p)] TO MONTH         TODO: missing support for EXA Datatype, check Oracle Engine
    "TIMESTAMP": sqltypes.TIMESTAMP,
    "VARCHAR": sqltypes.VARCHAR,
}


class EXACompiler(compiler.SQLCompiler):
    # Fields Exasol's EXTRACT accepts: YEAR, MONTH, DAY for DATE; TIMESTAMP and
    # INTERVAL DAY TO SECOND add HOUR, MINUTE, SECOND. See the Exasol EXTRACT reference:
    # https://docs.exasol.com/db/latest/sql_references/functions/alphabeticallistfunctions/extract.htm
    _supported_extract_fields = frozenset(
        {"year", "month", "day", "hour", "minute", "second"}
    )

    def visit_extract(self, extract, **kw):
        if extract.field.lower() not in self._supported_extract_fields:
            raise sa_exc.CompileError(
                f"EXTRACT field '{extract.field}' is not supported "
                f"supported fields are: {self._supported_extract_fields}."
                "by the Exasol dialect"
            )
        return super().visit_extract(extract, **kw)

    def visit_now_func(self, fn, **kw):
        return "CURRENT_TIMESTAMP"

    def visit_char_length_func(self, fn, **kw):
        return "length%s" % self.function_argspec(fn)

    def limit_clause(self, select, **kw):
        text = ""
        if select._limit is not None:
            text += "\n LIMIT %d" % int(select._limit)
        if select._offset is not None:
            text += "\n OFFSET %d" % int(select._offset)

        return text

    def for_update_clause(self, select, **kw):
        # Exasol has no "FOR UPDATE"
        util.warn("EXASolution does not support SELECT ... FOR UPDATE")
        return ""

    def default_from(self):
        """Called when a ``SELECT`` statement has no froms,
        and no ``FROM`` clause is to be appended.
        """
        return " FROM DUAL"

    def visit_empty_set_expr(self, type_, **kw):
        return "SELECT 1 FROM DUAL WHERE 1!=1"

    def visit_floordiv_binary(self, binary, operator, **kw):
        return "FLOOR(%s)" % (
            self.process(binary.left, **kw) + " / " + self.process(binary.right, **kw)
        )


class EXADDLCompiler(compiler.DDLCompiler):
    def get_column_specification(self, column, **kwargs):
        colspec = self.preparer.format_column(column)
        colspec += " " + self.dialect.type_compiler.process(column.type)
        if (
            column is column.table._autoincrement_column
            and True
            and (column.default is None or isinstance(column.default, schema.Sequence))
        ):
            colspec += " IDENTITY"
            if isinstance(column.default, schema.Sequence) and column.default.start > 0:
                colspec += " " + str(column.default.start)
        else:
            default = self.get_column_default_string(column)
            if default is not None:
                colspec += " DEFAULT " + default

        if not column.nullable:
            colspec += " NOT NULL"
        return colspec

    def create_table_constraints(self, table, _include_foreign_key_constraints=None):
        # Exasol does not support FK constraints that reference
        # the table being created. Thus, these need to be created
        # via ALTER TABLE after table creation
        # TODO: FKs that reference other tables could be inlined
        # the create rule could be more specific but for now, ALTER
        # TABLE for all FKs work.
        for c in [
            c for c in table._sorted_constraints if isinstance(c, ForeignKeyConstraint)
        ]:
            c._create_rule = lambda: False
            event.listen(table, "after_create", AddConstraint(c))
        return super().create_table_constraints(table)

    def visit_add_constraint(self, create, **kw):
        if isinstance(create.element, DistributeByConstraint):
            return "ALTER TABLE {} {}".format(
                self.preparer.format_table(create.element.table),
                self.process(create.element),
            )
        return super().visit_add_constraint(create)

    def visit_drop_constraint(self, drop, **kw):
        if isinstance(drop.element, DistributeByConstraint):
            return "ALTER TABLE %s DROP DISTRIBUTION KEYS" % (
                self.preparer.format_table(drop.element.table)
            )
        return super().visit_drop_constraint(drop)

    def visit_distribute_by_constraint(self, constraint, **kw):
        return "DISTRIBUTE BY " + ",".join(c.name for c in constraint.columns)

    def define_constraint_remote_table(self, constraint, table, preparer):
        """Format the remote table clause of a CREATE CONSTRAINT clause."""
        return preparer.format_table(table, use_schema=True)

    def visit_create_index(self, create, **kw):
        """Exasol manages indexes internally"""
        raise sqlalchemy.exc.CompileError(
            "Not Supported: " + self.visit_create_index.__doc__
        )

    def visit_drop_index(self, drop, **kw):
        """Exasol manages indexes internally"""
        raise sqlalchemy.exc.CompileError(
            "Not Supported: " + self.visit_drop_index.__doc__
        )


class EXATypeCompiler(compiler.GenericTypeCompiler):
    """Type compiler for Exasol (Only tested for WebSocket).

    Policy:
    - Do NOT override types Exasol already supports well via native names/aliases
      (BIGINT/INTEGER/SMALLINT, NUMERIC/DECIMAL, FLOAT/REAL/DOUBLE, etc.).
    - Only override types that Exasol doesn't have as first-class SQL type or
      where SQLAlchemy may emit a name Exasol won't accept (e.g. TIME, DATETIME,
      TEXT/LOB-ish types, UUID, binary types, ENUM).
    - For long text, use explicit VARCHAR(n) for reflection stability.
    """

    # Exasol VARCHAR max length (per docs https://docs.exasol.com/db/latest/sql_references/data_types/datatypedetails.htm#Stringdatatypes)
    _MAX_VARCHAR_SIZE = 2_000_000

    # ---- helpers ----

    def _varchar(self, length: int | None) -> str:
        """Render Exasol VARCHAR(n). Default to max if None, 0, or the max is exceeded."""
        n = int(length) if length else self._MAX_VARCHAR_SIZE
        if n > self._MAX_VARCHAR_SIZE:
            n = self._MAX_VARCHAR_SIZE
        return f"VARCHAR({n})"

    def _varchar_max(self) -> str:
        """Exasol 'CLOB' is an alias; we emit explicit max VARCHAR for stability."""
        return f"VARCHAR({self._MAX_VARCHAR_SIZE})"

    def _timestamp(self) -> str:
        return "TIMESTAMP"

    # ---- Date / Time ----

    def visit_DATETIME(self, type_: sqltypes.DateTime, **kw: Any) -> str:
        # Some SQLAlchemy versions dispatch DateTime() as DATETIME; Exasol uses TIMESTAMP.
        return self._timestamp()

    def visit_datetime(self, type_: sqltypes.DateTime, **kw: Any) -> str:
        return self.visit_DATETIME(type_, **kw)

    def visit_TIME(self, type_: sqltypes.Time, **kw: Any) -> str:
        return self._varchar(16)

    def visit_time(self, type_: sqltypes.Time, **kw: Any) -> str:
        return self.visit_TIME(type_, **kw)

    # ---- UUID ----

    def visit_UUID(self, type_: sqltypes.Uuid[Any], **kw: Any) -> str:
        # Exasol has no native UUID type.
        raise sa_exc.CompileError("UUID is not supported by the Exasol dialect")

    def visit_uuid(self, type_: sqltypes.Uuid[Any], **kw: Any) -> str:
        return self.visit_UUID(type_, **kw)

    # ---- Binary / blobs ----
    def visit_BLOB(self, type_: sqltypes.LargeBinary, **kw: Any) -> str:
        raise sa_exc.CompileError("BLOB is not supported by the Exasol dialect")

    def visit_BINARY(self, type_: sqltypes.BINARY, **kw: Any) -> str:
        raise sa_exc.CompileError("BINARY is not supported by the Exasol dialect")

    def visit_VARBINARY(self, type_: sqltypes.VARBINARY, **kw: Any) -> str:
        raise sa_exc.CompileError("VARBINARY is not supported by the Exasol dialect")

    # ---- Text / long strings ----

    def visit_TEXT(self, type_: sqltypes.Text, **kw: Any) -> str:
        # Exasol has no TEXT type; treat as large string (explicit max VARCHAR).
        return self._varchar_max()

    def visit_text(self, type_: sqltypes.Text, **kw: Any) -> str:
        return self._varchar_max()

    def visit_CLOB(self, type_: sqltypes.CLOB, **kw: Any) -> str:
        return self._varchar_max()

    def visit_NCLOB(self, type_: sqltypes.Text, **kw: Any) -> str:
        return self._varchar_max()

    def visit_unicode_text(self, type_: sqltypes.UnicodeText, **kw: Any) -> str:
        return self._varchar_max()

    def visit_string(self, type_: sqltypes.String, **kw: Any) -> str:
        # SA String(length) -> VARCHAR(length); String() -> VARCHAR(max) (Exasol requires length)
        return self._varchar(getattr(type_, "length", None))

    def visit_unicode(self, type_: sqltypes.Unicode, **kw: Any) -> str:
        # Same policy as String
        return self._varchar(getattr(type_, "length", None))

    # ---- ENUM ----

    def visit_enum(self, type_: sqltypes.Enum, **kw: Any) -> str:
        # Exasol has no ENUM; store as VARCHAR(length_of_longest_value) or max VARCHAR.
        enums = list(getattr(type_, "enums", []) or [])
        if enums:
            max_len = max(len(str(v)) for v in enums)
            return self._varchar(max_len)
        return self._varchar(None)


class EXAIdentifierPreparer(compiler.IdentifierPreparer):
    reserved_words = RESERVED_WORDS
    illegal_initial_characters = compiler.ILLEGAL_INITIAL_CHARACTERS.union("_")


class EXAExecutionContext(default.DefaultExecutionContext):
    def post_exec(self):
        self._rowcount = self.cursor.rowcount

    def fire_sequence(self, default, type_):
        raise NotImplemented

    def get_insert_default(self, column):
        if column.default.is_sequence:
            return "DEFAULT"
        else:
            return super().get_insert_default(column)

    def get_lastrowid(self):
        columns = self.compiled.sql_compiler.statement.table.columns
        autoinc_pk_columns = [
            c.name for c in columns if c.autoincrement and c.primary_key
        ]
        if not autoinc_pk_columns:
            return None
        if len(autoinc_pk_columns) > 1:
            msg = "Table with more than one autoincrement, primary key Column!"
            util.warn(msg)
            raise Exception(msg)

        id_col = self.dialect.denormalize_name(autoinc_pk_columns[0])
        table = self.compiled.sql_compiler.statement.table.name
        table = self.dialect.denormalize_name(table)

        def _get_schema(sql_compiler, dialect):
            """Get the schema while taking the translation-map and the de-normalization into account"""
            translate_map = sql_compiler.schema_translate_map
            schema_dispatcher = translate_map if translate_map else {}
            tmp_schema = sql_compiler.statement.table.schema
            tmp_schema = (
                schema_dispatcher[tmp_schema]
                if tmp_schema in schema_dispatcher
                else tmp_schema
            )
            return dialect.denormalize_name(tmp_schema)

        query = (
            "SELECT column_identity FROM SYS.EXA_ALL_COLUMNS "
            "WHERE column_object_type = 'TABLE' "
            "AND column_table = ? "
            "AND column_name = ?"
        )
        params = [table, id_col]

        if found_schema := _get_schema(self.compiled.sql_compiler, self.dialect):
            query += " AND column_schema = ?"
            params.append(found_schema)

        with closing(self.create_cursor()) as cursor:
            cursor.execute(query, params)
            result = cursor.fetchone()
            return int(result[0])

    def should_autocommit_text(self, statement):
        return AUTOCOMMIT_REGEXP.match(statement)


def _warn_query_moved(method: str, constant: str) -> None:
    warnings.warn(
        f"EXADialect.{method} is deprecated and will be removed in the future. "
        f"Use sqlalchemy_exasol.queries.{constant} instead.",
        SqlaExasolDeprecationWarning,
        stacklevel=3,
    )


class EXADialect(default.DefaultDialect):

    def _resolve_query(self, method: str, constant: str) -> str:
        """
        Return the query for reflection. If a subclass overrides the deprecated
        ``method``, keep honouring the override and warn about it. Otherwise,
        use the constant from ``sqlalchemy_exasol.queries`` directly.
        """
        if getattr(type(self), method) is not getattr(EXADialect, method):
            warnings.warn(
                f"Overriding EXADialect.{method} is deprecated and will stop "
                f"working in the future. Use sqlalchemy_exasol.queries.{constant} "
                "instead.",
                SqlaExasolDeprecationWarning,
                stacklevel=3,
            )
            return getattr(self, method)()
        return getattr(queries, constant)

    name = "exasol"
    max_identifier_length = 128
    supports_native_boolean = True
    supports_native_decimal = True
    supports_alter = True
    supports_comments = True
    # While inline column comments are supported by Exasol, this is not the case for
    # a table comment. This is done in a subsequent step.
    inline_comments = False
    supports_unicode_statements = True
    supports_unicode_binds = True
    supports_default_values = True
    supports_empty_insert = False
    supports_sequences = False
    supports_is_distinct_from = False
    # sequences_optional = True
    # controls in SQLAlchemy base which columns are part of an insert statement
    # postfetch_lastrowid = True
    supports_cast = True
    requires_name_normalize = True
    cte_follows_insert = True

    default_paramstyle = "qmark"
    execution_ctx_cls = EXAExecutionContext
    statement_compiler = EXACompiler
    ddl_compiler = EXADDLCompiler
    type_compiler = EXATypeCompiler
    preparer = EXAIdentifierPreparer
    ischema_names = ischema_names
    colspecs = colspecs
    isolation_level = None
    server_version_info = None

    def __init__(self, isolation_level=None, native_datetime=False, **kwargs):
        default.DefaultDialect.__init__(self, **kwargs)
        self.isolation_level = isolation_level

    _isolation_lookup = {"SERIALIZABLE": 0}

    def _get_server_version_info(self, connection):
        if self.server_version_info is None:
            query = (
                "select PARAM_VALUE from SYS.EXA_METADATA"
                " where PARAM_NAME = 'databaseProductVersion'"
            )
            result = connection.execute(sql.text(query)).fetchone()[0].split(".")
            major, minor, patch = 0, 0, 0
            major = int(result[0])
            minor = int(result[1])
            try:
                # last version position can something like: '12-S' or 'RC2'
                # might fail with ValueError
                patch = int(result[2].split("-")[0])
            except ValueError:
                # ignore if there is some funky string in the patch field
                pass
            self.server_version_info = (major, minor, patch)

        # return cached info
        return self.server_version_info

    def _get_default_schema_name(self, connection):
        """
        Default schema is derived from current connections url
        or 'SYS'. Tables in 'SYS' are not reflectable!
        """
        schema = None
        schema = self._get_schema_from_url(connection, schema)
        if schema is None:
            schema = self.normalize_name("SYS")
        return schema

    def _get_schema_from_url(self, connection, schema):
        if connection.engine.url is not None and connection.engine.url != "":
            schema = self.normalize_name(
                connection.engine.url.translate_connect_args().get("database")
            )
        return schema

    def normalize_name(self, name):
        """
        Converting Exasol case-insensitive identifiers (upper case)
        to  SQLAlchemy case-insensitive identifiers (lower case)
        """
        if name is None:
            return None
        if name.upper() == name and not self.identifier_preparer._requires_quotes(
            name.lower()
        ):
            return name.lower()
        elif name.lower() == name:
            return quoted_name(name, quote=True)
        else:
            return name

    def denormalize_name(self, name):
        """
        Converting SQLAlchemy case-insensitive identifiers (lower case)
        to  Exasol case-insensitive identifiers (upper case)
        """
        if name is None or len(name) == 0:
            return None
        elif name.lower() == name and not self.identifier_preparer._requires_quotes(
            name.lower()
        ):
            name = name.upper()
        return name

    def get_isolation_level(self, connection):
        return "SERIALIZABLE"

    def on_connect(self):
        # TODO: set isolation level
        pass

    def _get_schema_names_query(self, connection, **kw):
        return "select SCHEMA_NAME from SYS.EXA_SCHEMAS"

    # never called during reflection
    @reflection.cache
    def get_schema_names(self, connection, **kw):
        sql_statement = self._get_schema_names_query(connection, **kw)
        result = connection.execute(sql.text(sql_statement))
        return [self.normalize_name(row[0]) for row in result]

    @staticmethod
    def _get_schema_replacement_string(schema_name) -> str:
        if schema_name is None:
            return "CURRENT_SCHEMA"
        return ":schema"

    def _get_schema_for_input_or_current(self, connection, schema):
        schema = self._get_schema_for_input(connection, schema)
        if schema is None:
            schema = self._get_current_schema(connection)
        return self.denormalize_name(schema)

    def _get_schema_for_input(self, connection: Connection, schema: str | None):
        if not schema:
            backup_schema = self._get_schema_from_url(connection, schema)
            if backup_schema:
                # need to convert to str as quoted text cannot be modified with
                # the denormalize_name operations
                schema = str(backup_schema)

        return self.denormalize_name(schema)

    @staticmethod
    def _get_current_schema(connection):
        sql_statement = "SELECT CURRENT_SCHEMA"
        current_schema = connection.execute(sql.text(sql_statement)).fetchone()[0]
        return current_schema

    @reflection.cache
    def get_table_names(self, connection, schema, **kw):
        schema = self._get_schema_for_input(connection, schema)
        sql_statement = (
            "SELECT table_name FROM  SYS.EXA_ALL_TABLES WHERE table_schema = "
        )
        if schema is None:
            sql_statement += "CURRENT_SCHEMA ORDER BY table_name"
            result = connection.execute(sql.text(sql_statement))
        else:
            sql_statement += ":schema ORDER BY table_name"
            result = connection.execute(
                sql.text(sql_statement), {"schema": self.denormalize_name(schema)}
            )
        tables = [self.normalize_name(row[0]) for row in result]
        return tables

    @reflection.cache
    def has_table(self, connection, table_name, schema=None, **kw) -> bool:
        self._ensure_has_table_connection(connection)

        schema = self._get_schema_for_input(connection, schema)
        sql_statement = (
            "SELECT OBJECT_NAME FROM SYS.EXA_ALL_OBJECTS "
            "WHERE OBJECT_TYPE IN ('TABLE', 'VIEW') "
            "AND OBJECT_NAME = :table_name "
        )
        if schema is not None:
            sql_statement += "AND ROOT_NAME = :schema"

        result = connection.execute(
            sql.text(sql_statement),
            {
                "table_name": self.denormalize_name(table_name),
                "schema": self.denormalize_name(schema),
            },
        )
        row = result.fetchone()
        return row is not None

    @reflection.cache
    def get_view_names(self, connection, schema=None, **kw):
        schema_name = self._get_schema_for_input(connection, schema)
        sql_statement = "SELECT view_name FROM  SYS.EXA_ALL_VIEWS WHERE view_schema = "
        if schema_name is None:
            sql_statement += "CURRENT_SCHEMA ORDER BY view_name"
            result = connection.execute(sql.text(sql_statement))
        else:
            sql_statement += ":schema ORDER BY view_name"
            result = connection.execute(
                sql.text(sql_statement), {"schema": self.denormalize_name(schema_name)}
            )
        return [self.normalize_name(row[0]) for row in result]

    @reflection.cache
    def get_view_definition(self, connection, view_name, schema=None, **kw):
        schema_name = self._get_schema_for_input(connection, schema)
        sql_statement = "SELECT view_text FROM sys.exa_all_views WHERE view_name = :view_name AND view_schema = "
        if schema_name is None:
            sql_statement += "CURRENT_SCHEMA"
        else:
            sql_statement += ":schema"
        result = connection.execute(
            sql.text(sql_statement),
            {
                "view_name": self.denormalize_name(view_name),
                "schema": self.denormalize_name(schema_name),
            },
        ).scalar()
        if result:
            return result
        raise sqlalchemy.exc.NoSuchTableError(
            f"{schema_name}.{view_name}" if schema_name else view_name
        )

    @staticmethod
    def quote_string_value(string_value):
        return "'%s'" % (string_value.replace("'", "''"))

    @staticmethod
    def get_column_sql_query_str():
        _warn_query_moved("get_column_sql_query_str", "GET_COLUMNS")
        return queries.GET_COLUMNS

    @staticmethod
    def get_column_comments_sql_query_str() -> str:
        _warn_query_moved("get_column_comments_sql_query_str", "GET_COLUMN_COMMENTS")
        return queries.GET_COLUMN_COMMENTS

    @staticmethod
    def get_table_comments_sql_query_str() -> str:
        _warn_query_moved("get_table_comments_sql_query_str", "GET_TABLE_COMMENT")
        return queries.GET_TABLE_COMMENT

    def _resolve_schema_table(
        self,
        connection: Connection,
        table: str,
        schema: str | None = None,
    ):
        normalized_schema = self._get_schema_for_input(connection, schema)
        normalized_table = self.denormalize_name(table)

        if not self.has_table(
            connection=connection, table_name=normalized_table, schema=normalized_schema
        ):
            identifier = normalized_table
            if normalized_schema is not None:
                identifier = f"{normalized_schema}.{normalized_table}"
            raise sqlalchemy.exc.NoSuchTableError(identifier)

        return normalized_schema, normalized_table

    def _resolve_schema(
        self,
        connection: Connection,
        schema: str | None = None,
    ):
        normalized_schema = self._get_schema_for_input_or_current(connection, schema)

        if not self.has_schema(
            connection=connection, schema_name=self.normalize_name(normalized_schema)
        ):
            raise NoSuchSchemaError(normalized_schema)

        return normalized_schema

    def _get_column_comments(
        self,
        connection: Connection,
        table_name: str,
        schema: str | None = None,
    ) -> dict[str, str | None]:
        result = connection.execute(
            sql.text(
                self._resolve_query(
                    "get_column_comments_sql_query_str", "GET_COLUMN_COMMENTS"
                )
            ),
            {
                "schema": schema,
                "table_name": table_name,
            },
        )
        return {
            row._mapping["column_name"].upper(): row._mapping["comment"]
            for row in result
        }

    @reflection.cache
    def get_table_comment(
        self,
        connection: Connection,
        table_name: str,
        schema: str | None = None,
        **kw: Any,  # pylint: disable=unused-argument
    ) -> ReflectedTableComment:
        schema_name, table_name = self._resolve_schema_table(
            connection=connection,
            table=table_name,
            schema=schema,
        )

        result = (
            connection.execute(
                sql.text(
                    self._resolve_query(
                        "get_table_comments_sql_query_str", "GET_TABLE_COMMENT"
                    )
                ),
                {
                    "schema": schema_name,
                    "table_name": table_name,
                },
            )
            .mappings()
            .one_or_none()
        )
        if result is None:
            return ReflectedTableComment(text=None)
        return ReflectedTableComment(text=result.get("text"))

    @reflection.cache
    def get_schema_comment(
        self,
        connection: Connection,
        schema: str | None = None,
        **kw: Any,  # pylint: disable=unused-argument
    ) -> ReflectedSchemaComment:
        """
        Return the comment of the given schema, or of the current schema if
        none is given. Raises ``NoSuchSchemaError`` if the schema does not exist.
        """
        schema_name = self._resolve_schema(connection=connection, schema=schema)

        result = (
            connection.execute(
                sql.text(queries.GET_SCHEMA_COMMENT),
                {"schema": schema_name},
            )
            .mappings()
            .one_or_none()
        )
        if result is None:
            return ReflectedSchemaComment(text=None)
        return ReflectedSchemaComment(text=result.get("text"))

    @reflection.cache
    def get_multi_schema_comment(
        self,
        connection: Connection,
        **kw: Any,  # pylint: disable=unused-argument
    ) -> dict[SchemaKey, ReflectedSchemaComment]:
        """
        Return the comments of all schemas, keyed by schema name.
        """
        result = connection.execute(sql.text(queries.GET_SCHEMA_COMMENTS))
        return {
            self.normalize_name(row._mapping["schema"]): ReflectedSchemaComment(
                text=row._mapping["text"]
            )
            for row in result
        }

    @reflection.cache
    def _get_columns(
        self,
        connection: Connection,
        table_name: str,
        schema: str | None = None,
        **kw: Any,
    ):
        sql_statement = self._resolve_query(
            "get_column_sql_query_str", "GET_COLUMNS"
        ).format(
            schema=self._get_schema_replacement_string(schema_name=schema),
            table=":table",
        )
        result = connection.execute(
            sql.text(sql_statement),
            {
                "schema": schema,
                "table": table_name,
            },
        )
        return [ColumnMetadata(*column_metadata) for column_metadata in result]

    @reflection.cache
    def get_columns(
        self,
        connection: Connection,
        table_name: str | None,
        schema: str | None = None,
        **kw: Any,
    ) -> list[ReflectedColumn]:

        if table_name is None:
            return []

        schema_name, table_name = self._resolve_schema_table(
            connection=connection, table=table_name, schema=schema
        )

        column_metadata_rows = self._get_columns(
            connection,
            table_name=table_name,
            schema=schema_name,
            **kw,
        )
        column_comments = self._get_column_comments(
            connection=connection,
            table_name=table_name,
            schema=schema_name,
        )

        columns: list[ReflectedColumn] = []
        for column_metadata in column_metadata_rows:
            coltype = self._get_coltype(column_metadata)

            reflected_column: Any = {
                "name": self.normalize_name(column_metadata.colname),
                "type": coltype,
                "nullable": column_metadata.nullable,
                "default": column_metadata.default,
                "is_distribution_key": column_metadata.is_distribution_key,
                "comment": column_comments.get(column_metadata.colname.upper()),
            }
            identity = column_metadata.identity
            if identity:
                identity = int(identity)
            # if we have a positive identity value add a sequence
            if identity is not None and identity >= 0:
                reflected_column["sequence"] = {"name": ""}
                # TODO: we have to possibility to encode the current identity value count
                # into the column metadata. But the consequence is that it would also be used
                # as start value in CREATE statements. For now the current value is ignored.
                # Add it by changing the dict to: {'name':'', 'start': int(identity)}

            columns.append(reflected_column)
        return columns

    def _get_coltype(self, column_metadata: ColumnMetadata) -> TypeEngine:
        """Map reflected column metadata to a SQLAlchemy type."""
        # FIXME: Missing type support: INTERVAL DAY [(p)] TO SECOND [(fp)], INTERVAL YEAR[(p)] TO MONTH

        # remove ASCII, UTF8 and spaces from char-like types
        coltype = re.sub(r"ASCII|UTF8| ", "", column_metadata.coltype)
        # remove precision and scale addition from numeric types
        coltype = re.sub(r"\(\d+(\,\d+)?\)", "", coltype)
        try:
            if coltype == "VARCHAR":
                return sqltypes.VARCHAR(column_metadata.length)
            elif coltype == "CHAR":
                return sqltypes.CHAR(column_metadata.length)
            elif coltype == "DECIMAL":
                # Websocket metadata still reports some integer-backed columns as
                # DECIMAL(p,0). Normalize the small exact numerics back to INTEGER so
                # reflection matches the SQLAlchemy suite and user expectations.
                if column_metadata.scale == 0 and column_metadata.precision <= 18:
                    return sqltypes.INTEGER()
                return sqltypes.DECIMAL(
                    column_metadata.precision, column_metadata.scale
                )
            else:
                return self.ischema_names[coltype]()
        except KeyError:
            util.warn(
                f"Did not recognize type '{coltype}' of column '{column_metadata.colname}'"
            )
            return sqltypes.NULLTYPE

    @staticmethod
    def _get_constraint_sql_str(schema, table_name, contraint_type):
        return (
            "SELECT "
            "constraint_name, "
            "column_name, "
            "referenced_schema, "
            "referenced_table, "
            "referenced_column, "
            "constraint_table, "
            "constraint_type "
            "FROM SYS.EXA_ALL_CONSTRAINT_COLUMNS "
            "WHERE "
            f"constraint_schema={schema} AND "
            f"constraint_table={table_name} AND "
            f"constraint_type='{contraint_type}' "
            "ORDER BY ordinal_position"
        )

    @reflection.cache
    def _get_pk_constraint(self, connection, table_name, schema, **kw):
        schema_name, table_name = self._resolve_schema_table(
            connection=connection, table=table_name, schema=schema
        )

        sql_statement = self._get_constraint_sql_str(
            schema=self._get_schema_replacement_string(schema_name=schema_name),
            table_name=":table",
            contraint_type="PRIMARY KEY",
        )
        result = connection.execute(
            sql.text(sql_statement),
            {
                "schema": schema_name,
                "table": table_name,
            },
        )
        pkeys = []
        constraint_name = None
        for row in list(result):
            if (row[5] != table_name and table_name is not None) or row[
                6
            ] != "PRIMARY KEY":
                continue
            pkeys.append(self.normalize_name(row[1]))
            constraint_name = self.normalize_name(row[0])
        return {"constrained_columns": pkeys, "name": constraint_name}

    @reflection.cache
    def get_pk_constraint(self, connection, table_name, schema=None, **kw):
        if table_name is None:
            return None
        return self._get_pk_constraint(connection, table_name, schema=schema, **kw)

    @reflection.cache
    def _get_foreign_keys(
        self,
        connection: Connection,
        table_name: str,
        schema: str | None = None,
        **kw: Any,
    ):
        schema_name, table_name = self._resolve_schema_table(
            connection=connection, table=table_name, schema=schema
        )

        sql_statement = self._get_constraint_sql_str(
            schema=self._get_schema_replacement_string(schema_name=schema_name),
            table_name=":table",
            contraint_type="FOREIGN KEY",
        )
        result = connection.execute(
            sql.text(sql_statement),
            {
                "schema": schema_name,
                "table": table_name,
            },
        )
        return list(result)

    @reflection.cache
    def get_foreign_keys(
        self,
        connection: Connection,
        table_name: str | None,
        schema: str | None = None,
        **kw: Any,
    ):

        if table_name is None:
            return []

        schema_int = self._get_schema_for_input_or_current(connection, schema)

        def fkey_rec():
            return {
                "name": None,
                "constrained_columns": [],
                "referred_schema": None,
                "referred_table": None,
                "referred_columns": [],
            }

        fkeys: defaultdict[str, dict[str, Any]] = defaultdict(fkey_rec)
        constraints = self._get_foreign_keys(
            connection, table_name=table_name, schema=schema_int, **kw
        )
        for row in constraints:
            cons_name, local_column, remote_schema, remote_table, remote_column = (
                row[0],
                row[1],
                row[2],
                row[3],
                row[4],
            )
            rec = fkeys[self.normalize_name(cons_name)]
            rec["name"] = self.normalize_name(cons_name)
            local_cols, remote_cols = (
                rec["constrained_columns"],
                rec["referred_columns"],
            )

            if not rec["referred_table"]:
                rec["referred_table"] = self.normalize_name(remote_table)
                # we need to take care of calls without schema. the sqla test suite
                # expects referred_schema to be None if None is passed in to this function
                if schema is None and self.normalize_name(
                    schema_int
                ) == self.normalize_name(remote_schema):
                    rec["referred_schema"] = None
                else:
                    rec["referred_schema"] = self.normalize_name(remote_schema)

            local_cols.append(self.normalize_name(local_column))
            remote_cols.append(self.normalize_name(remote_column))

        return list(fkeys.values())

    @reflection.cache
    def get_indexes(self, connection, table_name, schema=None, **kw):
        """Exasol has no explicit indexes"""
        return []

    def type_descriptor(self, typeobj):
        """Return a DB-specific TypeEngine for a generic SA type."""
        if isinstance(typeobj, sqltypes.Time):
            return EXATimestring()
        return super().type_descriptor(typeobj)

    def do_execute(self, cursor, statement, parameters, context=None):
        try:
            return super().do_execute(cursor, statement, parameters, context)

        # PyExasol version 2.4.1 and newer already perform this mapping in the DB-API
        # layer. This can be removed only after
        # https://github.com/exasol/pyexasol/issues/411 is resolved and a new
        # PyExasol release containing the fix has been published. Tracked in
        # https://github.com/exasol/sqlalchemy-exasol/issues/814.
        except ExaQueryError as e:
            raise sa_exc.ProgrammingError(statement, parameters, e) from e
        except (ExaConnectionError, ExaCommunicationError) as e:
            raise sa_exc.OperationalError(statement, parameters, e) from e
        except ExaConcurrencyError as e:
            raise sa_exc.InterfaceError(statement, parameters, e) from e
        except ExaError as e:
            raise sa_exc.DatabaseError(statement, parameters, e) from e
