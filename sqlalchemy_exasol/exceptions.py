import sqlalchemy.exc


class NoSuchSchemaError(sqlalchemy.exc.InvalidRequestError):
    """Raised when a reflected schema does not exist, like ``NoSuchTableError``."""
