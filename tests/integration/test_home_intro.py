"""Specs for the authored homepage introduction (content/home.md, slug `home`).

The introduction is ordinary synced Markdown under a reserved slug, so its
exclusion from listings is covered by test_reserved_slug.py. These specs cover
how the homepage uses it.
"""

import html5lib
import pytest
from django.test import Client

from blog.sync import sync_content

pytestmark = pytest.mark.django_db

HEADLINE = "Engineering dependable systems."
PROSE = "I explore safety, reliability and resilience engineering."


def _doc(slug: str, *, title: str, body: str, status: str = "published") -> str:
    return (
        "---\n"
        f"title: {title}\n"
        f"slug: {slug}\n"
        "date: 2026-12-22\n"
        "kind: note\n"
        "tags: []\n"
        f"status: {status}\n"
        "---\n"
        f"{body}"
    )


def _sync(*, intro_status: str = "published", posts: int = 1) -> None:
    documents = {"home.md": _doc("home", title=HEADLINE, body=PROSE, status=intro_status)}
    for number in range(posts):
        documents[f"p{number}.md"] = _doc(f"p{number}", title=f"Post {number}", body="Body.")
    assert sync_content(documents, [], write=True).wrote


class DescribeHomeIntroduction:
    def it_shows_the_headline_and_prose_before_the_stream(self, client: Client) -> None:
        _sync()
        html = client.get("/").content.decode()
        assert f"<h1>{HEADLINE}</h1>" in html
        assert html.index(HEADLINE, html.index("<main")) < html.index(PROSE) < html.index("Post 0")

    def it_keeps_a_single_h1(self, client: Client) -> None:
        _sync()
        assert client.get("/").content.decode().count("<h1") == 1

    def it_puts_the_headline_in_the_page_title(self, client: Client) -> None:
        _sync()
        assert (
            f"<title>Jason Birchall &middot; {HEADLINE}</title>" in client.get("/").content.decode()
        )

    def it_does_not_list_the_introduction_as_a_post(self, client: Client) -> None:
        _sync()
        assert "/posts/home" not in client.get("/").content.decode()

    def it_falls_back_to_the_site_name_when_the_introduction_is_a_draft(
        self, client: Client
    ) -> None:
        _sync(intro_status="draft")
        html = client.get("/").content.decode()
        assert "<h1>Jason Birchall</h1>" in html
        assert HEADLINE not in html
        assert PROSE not in html
        assert "Post 0" in html

    def it_shows_the_introduction_on_the_first_page_only(self, client: Client) -> None:
        _sync(posts=21)
        second = client.get("/?page=2").content.decode()
        assert PROSE not in second
        assert second.count("<h1") == 1

    def it_is_valid_html5(self, client: Client) -> None:
        _sync()
        parser = html5lib.HTMLParser()
        parser.parse(client.get("/").content)
        assert parser.errors == []
