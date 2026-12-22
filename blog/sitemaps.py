"""Sitemaps for published posts and the tags actually in use.

URLs are plain strings, so the sitemap is valid before the post/tag views exist
(N4.2/N4.4); the entries resolve once those views land.
"""

import datetime

from django.contrib.sitemaps import Sitemap

from blog.enums import RESERVED_PAGES, RESERVED_SLUGS, Status
from blog.models import Post
from blog.research import tags_in_use, themes_with_intro


class PostSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self) -> list[Post]:
        return list(
            Post.objects.filter(is_active=True, status=Status.PUBLISHED.value)
            .exclude(slug__in=RESERVED_SLUGS)
            .order_by("-date", "-id")
        )

    def location(self, item) -> str:
        return f"/posts/{item.slug}"

    def lastmod(self, item) -> datetime.date:
        return item.date


class TagSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.4

    def items(self) -> list[str]:
        # Exactly the tag pages that answer 200: see views.tag_detail.
        return sorted(tags_in_use() | themes_with_intro())

    def location(self, item) -> str:
        return f"/tags/{item}"


class StaticSitemap(Sitemap):
    """Top-level pages that are not posts: /, /now, /about and /research."""

    changefreq = "monthly"
    priority = 0.5

    def items(self) -> list[str]:
        return sorted([*RESERVED_PAGES.values(), "/research"])

    def location(self, item) -> str:
        return item
