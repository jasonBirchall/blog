"""Regression specs: coding-activity telemetry is gone and cannot come back quietly.

The site used to publish WakaTime stats on /now, project names included (see
ADR-0005, withdrawn). These specs pin the removal from three sides: the
capability no longer exists in the code or the deploy tree, a populated legacy
table is dropped by the migration, and even a legacy table that somehow
survives is never read by any public output.
"""

import importlib.util
import json
from pathlib import Path

import pytest
from django.apps import apps
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client

from blog.search import search_posts
from blog.sync import sync_content

_ROOT = Path(__file__).resolve().parent.parent.parent
_LEGACY_TABLE = "blog_wakasnapshot"

# Synthetic stand-ins for private repository names. Deliberately not real.
PRIVATE_NAMES = ("acme-private-billing", "zz-internal-infra-secrets", "client-x-incident-0427")

# The shape the old sync stored: the re-serialised stats model, one row, pk=1.
_LEGACY_PAYLOAD = json.dumps(
    {
        "languages": [{"name": "Python", "percent": 100.0, "total_seconds": 3600.0}],
        "projects": [
            {"name": name, "percent": 33.3, "total_seconds": 1200.0} for name in PRIVATE_NAMES
        ],
        "total_seconds": 3600.0,
        "daily_average_seconds": 514.0,
        "range_start": "2026-12-15",
        "range_end": "2026-12-22",
    }
)

_PUBLIC_PATHS = (
    "/",
    "/now",
    "/about",
    "/archive/",
    "/tags/",
    "/tags/python",
    "/posts/hello",
    "/search?q=hello",
    "/feed.xml",
    "/sitemap.xml",
    "/robots.txt",
)


def _doc(slug: str, *, tags: str = "[]") -> str:
    return (
        "---\n"
        f"title: {slug.title()}\n"
        f"slug: {slug}\n"
        "date: 2026-12-01\n"
        "kind: note\n"
        f"tags: {tags}\n"
        "status: published\n"
        "---\n"
        f"Body of {slug}."
    )


def _sync_site() -> None:
    documents = {
        "now.md": _doc("now"),
        "about.md": _doc("about"),
        "hello.md": _doc("hello", tags="[python]"),
    }
    assert sync_content(documents, ["python"], write=True).wrote


def _insert_legacy_row() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            f"INSERT INTO {_LEGACY_TABLE} (id, payload, fetched_at) VALUES (1, %s, %s)",
            [_LEGACY_PAYLOAD, "2026-12-22 06:00:00"],
        )


class DescribeTheCapabilityIsGone:
    def it_has_no_wakatime_module(self) -> None:
        assert importlib.util.find_spec("blog.wakatime") is None

    def it_has_no_sync_command(self) -> None:
        with pytest.raises(CommandError, match="Unknown command"):
            call_command("sync_wakatime")

    def it_has_no_snapshot_model(self) -> None:
        names = {model.__name__ for model in apps.get_app_config("blog").get_models()}
        assert "WakaSnapshot" not in names

    @pytest.mark.django_db
    def it_has_no_snapshot_table_in_a_migrated_database(self) -> None:
        assert _LEGACY_TABLE not in connection.introspection.table_names()

    def it_leaves_no_collector_in_the_shipped_tree(self) -> None:
        # Code, templates, styles and deploy units must not mention the service.
        # The sops file is excluded: it is ciphertext, and removing the retired
        # key from it is a manual step that needs the age key.
        offenders = [
            str(path.relative_to(_ROOT))
            for top in ("blog", "config", "templates", "static", "deploy")
            for path in sorted((_ROOT / top).rglob("*"))
            if path.is_file()
            and "__pycache__" not in path.parts
            and ".terraform" not in path.parts
            and path.name != "secrets.sops.yaml"
            and "wakatime" in path.read_text(encoding="utf-8", errors="ignore").lower()
        ]
        assert offenders == []


@pytest.mark.django_db
class DescribeTheNowPage:
    def it_shows_no_coding_activity_section(self, client: Client) -> None:
        _sync_site()
        html = client.get("/now").content.decode()
        assert "Body of now." in html
        assert "Coding activity" not in html
        assert "now-stats" not in html
        assert "stat-bar" not in html


class DescribePersistedTelemetry:
    @pytest.mark.django_db(transaction=True)
    def it_is_dropped_by_the_migration_even_when_populated(self) -> None:
        try:
            MigrationExecutor(connection).migrate([("blog", "0006_wakasnapshot")])
            _insert_legacy_row()
            MigrationExecutor(connection).migrate([("blog", "0007_delete_wakasnapshot")])
            assert _LEGACY_TABLE not in connection.introspection.table_names()
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())

    @pytest.mark.django_db
    def it_never_reaches_a_public_output_even_if_a_legacy_table_survives(
        self, client: Client
    ) -> None:
        # Worst case: the box serves new code against a database the migration
        # never touched (or that was restored from an old backup).
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE TABLE {_LEGACY_TABLE} "
                "(id integer PRIMARY KEY, payload text NOT NULL, fetched_at datetime NOT NULL)"
            )
        _insert_legacy_row()
        _sync_site()

        for path in _PUBLIC_PATHS:
            response = client.get(path)
            assert response.status_code == 200, path
            body = response.content.decode()
            for name in PRIVATE_NAMES:
                assert name not in body, f"{name} leaked into {path}"

        for name in PRIVATE_NAMES:
            assert search_posts(name) == []
