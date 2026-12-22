"""Integration specs for the /now page (authored prose only).

Covers the authored-existence contract (404 on absent/draft) and the site-wide
invariants: no JavaScript, no cookies, valid HTML5. The page once carried
coding-activity stats; tests/integration/test_telemetry_removed.py pins their
removal.
"""

import html5lib
import pytest
from django.test import Client

from blog.sync import sync_content

pytestmark = pytest.mark.django_db

VOCAB = ["python"]


def _now_doc(*, status: str = "published", body: str = "Working on things.") -> str:
    return (
        "---\n"
        "title: Now\n"
        "slug: now\n"
        "date: 2026-06-10\n"
        "kind: note\n"
        "tags: []\n"
        f"status: {status}\n"
        "---\n"
        f"{body}"
    )


def _sync_now(*, status: str = "published", body: str = "Working on things.") -> None:
    assert sync_content({"now.md": _now_doc(status=status, body=body)}, VOCAB, write=True).wrote


class DescribeAuthoredExistence:
    def it_404s_when_now_is_absent(self, client: Client) -> None:
        assert client.get("/now").status_code == 404

    def it_404s_when_now_is_a_draft(self, client: Client) -> None:
        _sync_now(status="draft")
        assert client.get("/now").status_code == 404

    def it_renders_the_prose_when_published(self, client: Client) -> None:
        _sync_now(body="Currently between employers.")
        response = client.get("/now")
        assert response.status_code == 200
        assert "Currently between employers." in response.content.decode()


class DescribeSecurityInvariants:
    def it_shows_when_it_was_last_updated(self, client: Client) -> None:
        text = "---\ntitle: Now\nslug: now\ndate: 2026-07-06\nupdated: 2026-12-22\nkind: note\n"
        text += "tags: []\nstatus: published\n---\nBody."
        assert sync_content({"now.md": text}, VOCAB, write=True).wrote
        assert (
            '<time datetime="2026-12-22">22 December 2026</time>'
            in client.get("/now").content.decode()
        )

    def it_ships_no_javascript(self, client: Client) -> None:
        _sync_now()
        assert "<script" not in client.get("/now").content.decode()

    def it_sets_no_cookies(self, client: Client) -> None:
        _sync_now()
        assert client.get("/now").cookies == {}

    def it_is_valid_html5(self, client: Client) -> None:
        _sync_now()
        parser = html5lib.HTMLParser()
        parser.parse(client.get("/now").content)
        assert parser.errors == []
