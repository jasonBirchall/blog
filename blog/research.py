"""Research themes as the site presents them.

A theme is a tag flagged in tags.yml (ADR-0006). Its page is its tag page,
which exists while a published post carries the tag or the theme's authored
introduction is published (ADR-0007).
"""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from blog.enums import RESEARCH_THEMES, RESERVED_SLUGS, THEME_INTROS, Status, theme_intro_slug
from blog.models import Post
from blog.tags import TagDefinition, load_tag_definitions


def _load_themes() -> dict[str, TagDefinition]:
    themes = {
        definition.slug: definition
        for definition in load_tag_definitions(settings.TAG_VOCABULARY_PATH)
        if definition.theme
    }
    if tuple(themes) != RESEARCH_THEMES:
        raise ImproperlyConfigured(
            "The themes flagged in tags.yml and blog.enums.RESEARCH_THEMES must "
            f"list the same slugs in the same order: {tuple(themes)} != {RESEARCH_THEMES}"
        )
    return themes


# Read once at import, so a missing or inconsistent tags.yml stops the process
# at startup instead of failing the first request for a research page.
THEMES = _load_themes()


def tags_in_use() -> set[str]:
    """Slugs of tags carried by at least one published, listable post."""
    # Asked from the post side: excluding reserved slugs across the tag-to-post
    # join would drop any tag that a reserved page happens to share.
    slugs = (
        Post.objects.filter(is_active=True, status=Status.PUBLISHED.value)
        .exclude(slug__in=RESERVED_SLUGS)
        .values_list("tags__slug", flat=True)
    )
    return {slug for slug in slugs if slug}


def themes_with_intro() -> set[str]:
    """Slugs of themes whose authored introduction is published."""
    published = set(
        Post.objects.filter(
            is_active=True, status=Status.PUBLISHED.value, slug__in=THEME_INTROS
        ).values_list("slug", flat=True)
    )
    return {theme for theme in THEMES if theme_intro_slug(theme) in published}


def themes_with_pages() -> set[str]:
    """Slugs of themes whose tag page exists, so is safe to link to."""
    return (tags_in_use() & set(THEMES)) | themes_with_intro()
