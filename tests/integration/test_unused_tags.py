"""Specs: a vocabulary tag nobody has published under leaves no trace on the site.

Four of the six research themes start with no posts (ADR-0006). They must not
produce an empty page, a tag-index entry or a sitemap line.
"""

import pytest
from django.test import Client

from blog.sync import sync_content

pytestmark = pytest.mark.django_db

VOCAB = ["python", "resilience-engineering", "complex-systems"]


def _doc(slug: str, *, tags: str, status: str = "published") -> str:
    return (
        "---\n"
        f"title: {slug.title()}\n"
        f"slug: {slug}\n"
        "date: 2026-12-01\n"
        "kind: essay\n"
        f"tags: {tags}\n"
        f"status: {status}\n"
        "---\n"
        "Body."
    )


def _sync() -> None:
    documents = {
        "used.md": _doc("used", tags="[python]"),
        # A draft under a theme must not make the theme navigable either.
        "draft.md": _doc("draft", tags="[complex-systems]", status="draft"),
    }
    assert sync_content(documents, VOCAB, write=True).wrote


class DescribeAnUnusedVocabularyTag:
    def it_has_no_page(self, client: Client) -> None:
        _sync()
        assert client.get("/tags/resilience-engineering").status_code == 404
        assert client.get("/tags/python").status_code == 200

    def it_is_absent_from_the_tag_index(self, client: Client) -> None:
        _sync()
        index = client.get("/tags/").content.decode()
        assert "/tags/python" in index
        assert "resilience-engineering" not in index
        assert "complex-systems" not in index

    def it_is_absent_from_the_sitemap(self, client: Client) -> None:
        _sync()
        sitemap = client.get("/sitemap.xml").content.decode()
        assert "/tags/python" in sitemap
        assert "resilience-engineering" not in sitemap
        assert "complex-systems" not in sitemap

    def it_has_no_page_when_only_a_draft_uses_it(self, client: Client) -> None:
        _sync()
        assert client.get("/tags/complex-systems").status_code == 404
