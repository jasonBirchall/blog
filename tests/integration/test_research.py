"""Specs for the research section: /research and the theme tag pages.

A theme's page is its tag page. It exists while a published post carries the
tag or the theme's introduction (content/research-<slug>.md) is published, and
the introduction itself is never listed as a post (ADR-0007).
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

import html5lib
import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import Client, override_settings

from blog.enums import RESEARCH_THEMES
from blog.feeds import PostFeed
from blog.research import THEMES, _load_themes
from blog.search import search_posts
from blog.sync import sync_content

pytestmark = pytest.mark.django_db

VOCAB = [*RESEARCH_THEMES, "python"]
SAFETY = "safety-engineering"
PLATFORM = "platform-engineering"
_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def _doc(
    slug: str,
    *,
    tags: str = "[]",
    kind: str = "essay",
    status: str = "published",
    body: str = "Body.",
) -> str:
    return (
        "---\n"
        f"title: Title of {slug}\n"
        f"slug: {slug}\n"
        "date: 2026-12-01\n"
        f"kind: {kind}\n"
        f"tags: {tags}\n"
        f"status: {status}\n"
        "---\n"
        f"{body}"
    )


def _intro(theme: str, *, related: str = "[]", status: str = "published") -> str:
    body = f"Introword{theme} prose.\n\n## Open questions\n\n- Is it so?\n"
    return _doc(f"research-{theme}", tags=related, kind="note", status=status, body=body)


def _sync(*documents: str) -> None:
    files = {f"{n}.md": text for n, text in enumerate(documents)}
    assert sync_content(files, VOCAB, write=True).wrote


def _get(client: Client, path: str) -> str:
    response = client.get(path)
    assert response.status_code == 200, path
    return response.content.decode()


def _sitemap_paths(client: Client) -> set[str]:
    root = ET.fromstring(client.get("/sitemap.xml").content)
    return {urlparse(el.text or "").path for el in root.findall(".//sm:loc", _NS)}


class DescribeTheResearchLandingPage:
    def it_is_linked_from_the_primary_navigation(self, client: Client) -> None:
        html = _get(client, "/")
        nav = html[html.index('<nav aria-label="Primary">') : html.index("</nav>")]
        assert '<a href="/research">Research</a>' in nav

    def it_lists_every_theme_in_vocabulary_order_with_its_description(self, client: Client) -> None:
        html = _get(client, "/research")
        positions = [html.index(f"{theme.label}</") for theme in THEMES.values()]
        assert positions == sorted(positions)
        assert len(positions) == 6
        assert "AI-native engineering" in html
        for theme in THEMES.values():
            assert theme.description in html

    def it_links_only_the_themes_that_have_a_page(self, client: Client) -> None:
        _sync(
            _doc("essay", tags=f"[{PLATFORM}]"),
            _intro(SAFETY),
            _doc("hidden", tags="[complex-systems]", status="draft"),
            _intro("resilience-engineering", status="draft"),
        )
        html = _get(client, "/research")
        assert f'href="/tags/{PLATFORM}"' in html
        assert f'href="/tags/{SAFETY}"' in html
        for theme in set(RESEARCH_THEMES) - {PLATFORM, SAFETY}:
            assert f"/tags/{theme}" not in html
            assert client.get(f"/tags/{theme}").status_code == 404
        assert html.count("Nothing published yet.") == 4

    def it_renders_with_no_content_at_all(self, client: Client) -> None:
        html = _get(client, "/research")
        assert "/tags/" not in html.split("</nav>", 1)[1]
        assert html.count("Nothing published yet.") == 6

    def it_is_valid_html(self, client: Client) -> None:
        _sync(_intro(SAFETY, related=f"[{PLATFORM}]"), _doc("essay", tags=f"[{SAFETY}]"))
        for path in ("/research", f"/tags/{SAFETY}"):
            parser = html5lib.HTMLParser()
            parser.parse(client.get(path).content)
            assert parser.errors == [], path


class DescribeAThemePage:
    def it_shows_the_name_definition_and_authored_introduction(self, client: Client) -> None:
        _sync(_intro(SAFETY))
        html = _get(client, f"/tags/{SAFETY}")
        assert "<h1>Safety engineering</h1>" in html
        assert THEMES[SAFETY].description in html
        assert f"Introword{SAFETY} prose." in html
        assert "<h2>Open questions</h2>" in html

    def it_says_so_plainly_when_nothing_is_published_under_it(self, client: Client) -> None:
        _sync(_intro(SAFETY))
        html = _get(client, f"/tags/{SAFETY}")
        assert "Nothing published under this theme yet." in html
        assert "<h2>Essays</h2>" not in html
        assert "<h2>Related themes</h2>" not in html

    def it_groups_published_posts_by_kind_and_omits_empty_groups(self, client: Client) -> None:
        _sync(
            _doc("a-note", tags=f"[{SAFETY}]", kind="note"),
            _doc("an-essay", tags=f"[{SAFETY}]"),
            _doc("elsewhere", tags=f"[{PLATFORM}]"),
        )
        html = _get(client, f"/tags/{SAFETY}")
        essays, notes = html.index("<h2>Essays</h2>"), html.index("<h2>Notes</h2>")
        assert essays < html.index("/posts/an-essay") < notes < html.index("/posts/a-note")
        assert "/posts/elsewhere" not in html
        assert "<h2>Links</h2>" not in html
        assert "Nothing published under this theme yet." not in html

    def it_never_lists_a_draft_post(self, client: Client) -> None:
        _sync(_intro(SAFETY), _doc("secret", tags=f"[{SAFETY}]", status="draft"))
        html = _get(client, f"/tags/{SAFETY}")
        assert "secret" not in html
        assert "Nothing published under this theme yet." in html

    def it_never_shows_a_draft_introduction(self, client: Client) -> None:
        _sync(_intro(SAFETY, status="draft"), _doc("essay", tags=f"[{SAFETY}]"))
        html = _get(client, f"/tags/{SAFETY}")
        assert "Introword" not in html
        assert "Open questions" not in html
        assert "/posts/essay" in html

    def it_does_not_exist_when_only_a_draft_introduction_does(self, client: Client) -> None:
        _sync(_intro(SAFETY, status="draft"))
        assert client.get(f"/tags/{SAFETY}").status_code == 404

    def it_links_related_themes_only_when_they_have_a_page(self, client: Client) -> None:
        _sync(
            _intro(SAFETY, related=f"[{PLATFORM}, complex-systems, python]"),
            _doc("essay", tags=f"[{PLATFORM}]"),
        )
        html = _get(client, f"/tags/{SAFETY}")
        related = html[html.index("<h2>Related themes</h2>") :]
        assert f'<a href="/tags/{PLATFORM}">Platform engineering</a>' in related
        assert "Complex systems:" in related
        assert "/tags/complex-systems" not in related
        # A related tag that is not a theme is not a related theme.
        assert "python" not in related

    def it_leaves_ordinary_tag_pages_as_they_were(self, client: Client) -> None:
        _sync(_doc("p", tags="[python]"))
        html = _get(client, "/tags/python")
        assert "<h1>Tagged: python</h1>" in html
        assert 'class="entry"' in html

    def it_404s_for_an_unknown_topic(self, client: Client) -> None:
        assert client.get("/tags/quantum-engineering").status_code == 404
        assert client.get("/research/quantum-engineering").status_code == 404


class DescribeAThemeIntroductionAsContent:
    def it_is_not_listed_as_a_post_anywhere(self, client: Client) -> None:
        _sync(_intro(SAFETY, related=f"[{PLATFORM}]"), _doc("essay", tags=f"[{PLATFORM}]"))
        for path in ("/", "/archive/", "/tags/", f"/tags/{PLATFORM}"):
            assert f"research-{SAFETY}" not in _get(client, path), path
        assert [item.slug for item in PostFeed().items()] == ["essay"]
        assert search_posts(f"Introword{SAFETY}") == []

    def it_does_not_count_toward_the_tags_it_names_as_related(self, client: Client) -> None:
        _sync(
            _intro(SAFETY, related=f"[{PLATFORM}, complex-systems]"),
            _doc("e", tags=f"[{PLATFORM}]"),
        )
        index = _get(client, "/tags/")
        assert f'/tags/{PLATFORM}">{PLATFORM}</a> <span class="tag-count">1<' in index
        assert "complex-systems" not in index
        assert client.get("/tags/complex-systems").status_code == 404

    def it_redirects_its_post_url_to_the_theme_page(self, client: Client) -> None:
        _sync(_intro(SAFETY))
        response = client.get(f"/posts/research-{SAFETY}")
        assert response.status_code == 301
        assert response["Location"] == f"/tags/{SAFETY}"


class DescribeResearchInTheSitemap:
    def it_lists_the_landing_page_and_exactly_the_tag_pages_that_exist(
        self, client: Client
    ) -> None:
        _sync(
            # Introduction only; and its related tag is shared with a real post.
            _intro(SAFETY, related=f"[{PLATFORM}, complex-systems]"),
            _doc("essay", tags=f"[{PLATFORM}, python]"),
            _intro("resilience-engineering", status="draft"),
            _doc("hidden", tags="[reliability-engineering]", status="draft"),
        )
        paths = _sitemap_paths(client)
        assert "/research" in paths
        tag_paths = {path for path in paths if path.startswith("/tags/")}
        assert tag_paths == {f"/tags/{SAFETY}", f"/tags/{PLATFORM}", "/tags/python"}
        for path in tag_paths:
            assert client.get(path).status_code == 200
        assert not any("research-" in path for path in paths)


class DescribeResearchMetadata:
    def it_describes_a_theme_page_with_the_theme_definition(self, client: Client) -> None:
        _sync(_intro(SAFETY))
        html = _get(client, f"/tags/{SAFETY}")
        head = html[: html.index("</head>")]
        description = THEMES[SAFETY].description
        assert "<title>Safety engineering &middot; Jason Birchall</title>" in head
        assert f'<link rel="canonical" href="{settings.SITE_URL}/tags/{SAFETY}">' in head
        assert f'<meta name="description" content="{description}">' in head
        assert f'<meta property="og:description" content="{description}">' in head
        assert '<meta property="og:title" content="Safety engineering">' in head
        assert '<meta property="og:type" content="website">' in head
        assert "article:published_time" not in head

    def it_gives_the_landing_page_its_own_canonical_url_and_title(self, client: Client) -> None:
        html = _get(client, "/research")
        head = html[: html.index("</head>")]
        assert "<title>Research &middot; Jason Birchall</title>" in head
        assert f'<link rel="canonical" href="{settings.SITE_URL}/research">' in head
        assert '<meta property="og:title" content="Research">' in head
        assert '<meta name="description" content="The subjects I study and write about' in head


class DescribeThemeConfiguration:
    def it_matches_the_themes_flagged_in_the_committed_vocabulary(self) -> None:
        assert tuple(THEMES) == RESEARCH_THEMES

    def it_refuses_a_vocabulary_whose_themes_differ(self, tmp_path: Path) -> None:
        path = tmp_path / "tags.yml"
        path.write_text(
            "tags:\n  - slug: safety-engineering\n    theme: true\n    description: Harm.\n",
            encoding="utf-8",
        )
        with override_settings(TAG_VOCABULARY_PATH=path), pytest.raises(ImproperlyConfigured):
            _load_themes()
