from __future__ import annotations

from pathlib import Path

from exasol.toolbox.config import BaseConfig
from exasol.toolbox.nox.plugin import hookimpl
from pydantic import computed_field

DEFAULT_PORT = 8563
CONTAINER_SUFFIX = "test"
CONTAINER_NAME = f"db_container_{CONTAINER_SUFFIX}"


class StartDB:

    @hookimpl
    def pre_integration_tests_hook(self, session, config, context):
        db_version = getattr(context.known, "db_version", DEFAULT_DB_VERSION)
        session.run(
            "itde",
            "spawn-test-environment",
            "--create-certificates",
            "--environment-name",
            CONTAINER_SUFFIX,
            "--database-port-forward",
            f"{DEFAULT_PORT}",
            "--bucketfs-port-forward",
            f"{config.bucketfs_port}",
            "--docker-db-image-version",
            db_version,
            "--db-mem-size",
            "4GB",
            external=True,
        )


class StopDB:

    @hookimpl
    def post_integration_tests_hook(self, session, config, context):
        session.run("docker", "kill", CONTAINER_NAME, external=True)


class Config(BaseConfig):
    environment_name: str = CONTAINER_SUFFIX
    db_port: int = DEFAULT_PORT
    bucketfs_port: int = 2580
    connectors: list[str] = ["websocket"]
    integration_group: list[str] = ["exasol", "regression", "sqla"]

    @computed_field  # type: ignore[misc]
    @property
    def source_code_path(self) -> Path:
        """
        Path to the source code of the project.

        In sqlalchemy-exasol, this needs to be overridden due to a custom directory setup.
        This will be addressed in:
            https://github.com/exasol/sqlalchemy-exasol/issues/682
        """
        return self.root_path / self.project_name


PROJECT_CONFIG = Config(
    root_path=Path(__file__).parent,
    project_name="sqlalchemy_exasol",
    plugins_for_nox_sessions=(StartDB, StopDB),
    python_versions=("3.11", "3.12", "3.13", "3.14", "3.15"),
)

DEFAULT_DB_VERSION = PROJECT_CONFIG.exasol_versions[-1]
