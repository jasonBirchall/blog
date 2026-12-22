"""Specs for site identity in the document head and the feed.

Site name, description, author, canonical URL and Open Graph tags must agree
across pages, come from settings and synced content only, and never echo
request input.
"""

import html5lib
import pytest
from django.conf import settings
from django.test import Client

from blog.sync import sync_content

pytestmark = pytest.mark.django_db

_NS = "{http://www.w3.org/2005/Atom}"


def _doc(slug: str, *, title: str = "A Title", body: str = "First paragraph.") -> str:
    return (
        "---\n"
        f"title: {title}\n"
        f"slug: {slug}\n"
        "date: 2026-12-01\n"
        "kind: essay\n"
        "tags: []\n"
        "status: published\n"
        "---\n"
        f"{body}"
    )


def _sync(documents: dict[str, str]) -> None:
    assert sync_content(documents, [], write=True).wrote


def _head(client: Client, path: str) -> str:
    html = client.get(path).content.decode()
    return html[: html.index("</head>")]


class DescribeSiteIdentity:
    def it_is_named_for_its_author_not_the_placeholder(self) -> None:
        assert settings.SITE_NAME == "Jason Birchall"
        assert not settings.SITE_URL.endswith("/")

    @pytest.mark.parametrize("path", ["/", "/archive/", "/tags/", "/search"])
    def it_describes_listing_pages_with_the_site_defaults(self, client: Client, path: str) -> None:
        head = _head(client, path)
        assert "Jason Birchall" in head[head.index("<title>") : head.index("</title>")]
        assert f'<meta name="description" content="{settings.SITE_DESCRIPTION}">' in head
        assert '<meta name="author" content="Jason Birchall">' in head
        assert '<meta property="og:site_name" content="Jason Birchall">' in head
        assert '<meta property="og:type" content="website">' in head
        assert '<meta property="og:title" content="Jason Birchall">' in head
        assert "article:published_time" not in head

    def it_describes_a_post_with_its_own_title_and_excerpt(self, client: Client) -> None:
        _sync({"p.md": _doc("p", title="On Failure", body="Systems fail in layers.")})
        head = _head(client, "/posts/p")
        assert "<title>On Failure &middot; Jason Birchall</title>" in head
        assert '<meta name="description" content="Systems fail in layers.">' in head
        assert '<meta property="og:type" content="article">' in head
        assert '<meta property="og:title" content="On Failure">' in head
        assert '<meta property="og:description" content="Systems fail in layers.">' in head
        assert '<meta property="article:published_time" content="2026-12-01">' in head

    def it_escapes_authored_text_in_attributes(self, client: Client) -> None:
        _sync({"p.md": _doc("p", title="'\"Quoted\" & <b>bold</b>'", body='Say "hi" <now>.')})
        head = _head(client, "/posts/p")
        assert 'content="&quot;Quoted&quot; &amp; &lt;b&gt;bold&lt;/b&gt;"' in head
        assert "<b>bold</b>" not in head
        parser = html5lib.HTMLParser()
        parser.parse(client.get("/posts/p").content)
        assert parser.errors == []

    def it_adds_no_image_script_or_third_party_reference(self, client: Client) -> None:
        head = _head(client, "/")
        assert "og:image" not in head
        assert "<script" not in head
        urls = [part.split('"')[0] for part in head.split('="http')[1:]]
        assert all(url.startswith(("s://jasonbirchall.dev", "s://fosstodon.org")) for url in urls)


class DescribeCanonicalUrls:
    @pytest.mark.parametrize("path", ["/", "/archive/", "/tags/", "/search"])
    def it_is_the_site_url_plus_the_path(self, client: Client, path: str) -> None:
        head = _head(client, path)
        assert f'<link rel="canonical" href="{settings.SITE_URL}{path}">' in head
        assert f'<meta property="og:url" content="{settings.SITE_URL}{path}">' in head

    def it_uses_the_configured_host_not_the_request_host(self, client: Client) -> None:
        head = client.get("/", headers={"host": "testserver"}).content.decode()
        assert 'rel="canonical" href="http://testserver' not in head

    def it_never_echoes_query_parameters(self, client: Client) -> None:
        head = _head(client, "/search?q=zzcanary&page=zzcanary&utm_source=zzcanary")
        assert f'<link rel="canonical" href="{settings.SITE_URL}/search">' in head
        assert "zzcanary" not in head

    def it_keeps_the_page_number_on_later_pages(self, client: Client) -> None:
        _sync({f"p{n}.md": _doc(f"p{n}") for n in range(21)})
        assert f'<link rel="canonical" href="{settings.SITE_URL}/?page=2">' in _head(
            client, "/?page=2"
        )
        # An out-of-range request is clamped by the paginator, and so is the URL.
        assert f'href="{settings.SITE_URL}/?page=2">' in _head(client, "/?page=999")


class DescribeFeedIdentity:
    def it_carries_the_site_name_description_and_author(self, client: Client) -> None:
        import xml.etree.ElementTree as ET

        root = ET.fromstring(client.get("/feed.xml").content)
        assert root.findtext(f"{_NS}title") == "Jason Birchall"
        assert root.findtext(f"{_NS}subtitle") == settings.SITE_DESCRIPTION
        assert root.findtext(f"{_NS}author/{_NS}name") == "Jason Birchall"
        assert root.findtext(f"{_NS}author/{_NS}uri") == settings.SITE_URL


class DescribeSitemap:
    def it_lists_the_homepage(self, client: Client) -> None:
        assert b"<loc>http://testserver/</loc>" in client.get("/sitemap.xml").content
