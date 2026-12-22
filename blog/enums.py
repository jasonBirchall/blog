"""Content vocabulary as framework-free domain types.

These are pure Python (no Django import) so the markdown frontmatter parser can
share the exact same vocabulary as the ORM without depending on the framework.
"""

from enum import StrEnum


class Kind(StrEnum):
    ESSAY = "essay"
    LINK = "link"
    QUOTE = "quote"
    TIL = "til"
    NOTE = "note"


class Status(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"


# Slugs that render at their own top-level route (e.g. /now), not /posts/<slug>,
# mapped to that route. A reserved slug is synced through the normal content
# pipeline but excluded from the home stream, feed, archive, tag counts, search
# index, and the post sitemap. `home` is the homepage introduction.
RESERVED_PAGES = {"now": "/now", "about": "/about", "home": "/"}

# The research themes, in the order tags.yml lists them. tags.yml holds their
# names and descriptions; they are repeated here only so the reserved slugs
# below are known without reading a file. blog.research refuses to start if the
# two disagree.
RESEARCH_THEMES = (
    "safety-engineering",
    "reliability-engineering",
    "resilience-engineering",
    "complex-systems",
    "platform-engineering",
    "ai-native-engineering",
)


def theme_intro_slug(theme: str) -> str:
    """Slug of the authored introduction shown on a theme's tag page."""
    return f"research-{theme}"


# A theme's introduction is reserved like the pages above, but its route is the
# theme's existing tag page, which only exists while something is published
# there. So it is kept apart from RESERVED_PAGES, whose routes always exist.
THEME_INTROS = {theme_intro_slug(theme): f"/tags/{theme}" for theme in RESEARCH_THEMES}

RESERVED_SLUGS = frozenset(RESERVED_PAGES) | frozenset(THEME_INTROS)
