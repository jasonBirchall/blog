"""Sync content/ Markdown into the database.

Where the pure domain meets Django: validate first (reusing the content linter),
then upsert every post inside one transaction, so a bad post can never leave the
database half-written. Files that have vanished mark their posts inactive (a soft
delete, never destructive). Derived fields (body_html, excerpt) are regenerated.
"""

import html
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import nh3
from django.db import connection, transaction

from blog.enums import RESERVED_SLUGS, Status
from blog.frontmatter import LinkFrontmatter, QuoteFrontmatter, parse_document
from blog.linting import LintError, lint_content
from blog.models import Post, Tag
from blog.rendering import render_markdown
from blog.tags import derive_tag_name
from blog.wikilinks import SlugIndex

_EXCERPT_LIMIT = 280
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class SyncReport:
    errors: list[LintError] = field(default_factory=list)
    created: int = 0
    updated: int = 0
    deactivated: int = 0
    wrote: bool = False


def read_documents(content_dir: Path) -> dict[str, str]:
    return {
        str(path.relative_to(content_dir)): path.read_text(encoding="utf-8")
        for path in sorted(content_dir.rglob("*.md"))
    }


def _excerpt(body: str, index: SlugIndex) -> str:
    """The first paragraph as plain text, cut to whole sentences if it is long.

    The excerpt is shown as text (stream, feed summary, meta description), so
    the paragraph is rendered and its tags dropped: otherwise Markdown markers
    such as `_emphasis_` and `[[wikilinks]]` would show through.
    """
    rendered = render_markdown(body.strip().split("\n\n", 1)[0], slug_index=index)
    text = " ".join(html.unescape(nh3.clean(rendered, tags=set())).split())
    if len(text) <= _EXCERPT_LIMIT:
        return text
    kept = ""
    for sentence in _SENTENCE_BREAK.split(text):
        longer = f"{kept} {sentence}".strip()
        if len(longer) > _EXCERPT_LIMIT:
            break
        kept = longer
    # A first sentence over the limit: cut between words and say so.
    return kept or text[:_EXCERPT_LIMIT].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def _render_html(body: str, index: SlugIndex) -> str:
    return render_markdown(body, slug_index=index)


def _rebuild_search_index() -> None:
    """Refresh the FTS5 table from the published, active, non-reserved posts."""
    reserved = tuple(RESERVED_SLUGS)
    placeholders = ", ".join(["%s"] * len(reserved))
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM post_fts")
        cursor.execute(
            "INSERT INTO post_fts (slug, title, body) "
            "SELECT slug, title, body_markdown FROM blog_post "
            f"WHERE is_active = 1 AND status = %s AND slug NOT IN ({placeholders})",
            [Status.PUBLISHED.value, *reserved],
        )


def _block_fields(frontmatter: object) -> dict[str, str]:
    """Per-kind block columns: populated for link/quote, blank for other kinds."""
    fields = {
        "link_url": "",
        "link_source": "",
        "quote_text": "",
        "quote_source": "",
        "quote_url": "",
    }
    if isinstance(frontmatter, LinkFrontmatter):
        fields["link_url"] = str(frontmatter.link.url)
        fields["link_source"] = frontmatter.link.source
    elif isinstance(frontmatter, QuoteFrontmatter):
        fields["quote_text"] = frontmatter.quote.text
        fields["quote_source"] = frontmatter.quote.source
        fields["quote_url"] = str(frontmatter.quote.url) if frontmatter.quote.url else ""
    return fields


def _ensure_tags(slugs: Iterable[str]) -> list[Tag]:
    return [
        Tag.objects.get_or_create(slug=slug, defaults={"name": derive_tag_name(slug)})[0]
        for slug in slugs
    ]


def sync_content(
    documents: Mapping[str, str], vocabulary: Iterable[str], *, write: bool
) -> SyncReport:
    """Validate content and, when write=True and clean, upsert it transactionally."""
    errors = lint_content(documents, vocabulary)
    if errors or not write:
        return SyncReport(errors=errors)

    parsed = {path: parse_document(text) for path, text in documents.items()}
    index = {
        doc.frontmatter.slug: doc.frontmatter.title
        for doc in parsed.values()
        if doc.frontmatter.status == Status.PUBLISHED
    }

    created = updated = 0
    seen: set[str] = set()
    with transaction.atomic():
        for doc in parsed.values():
            frontmatter = doc.frontmatter
            post, was_created = Post.objects.update_or_create(
                slug=frontmatter.slug,
                defaults={
                    "title": frontmatter.title,
                    "date": frontmatter.date,
                    "updated": frontmatter.updated,
                    "kind": frontmatter.kind.value,
                    "body_markdown": doc.body,
                    "body_html": _render_html(doc.body, index),
                    "excerpt": _excerpt(doc.body, index),
                    "status": frontmatter.status.value,
                    "is_active": True,
                    "discuss_url": str(frontmatter.discuss) if frontmatter.discuss else "",
                    **_block_fields(frontmatter),
                },
            )
            post.tags.set(_ensure_tags(frontmatter.tags))
            seen.add(frontmatter.slug)
            created += int(was_created)
            updated += int(not was_created)
        deactivated = (
            Post.objects.filter(is_active=True).exclude(slug__in=seen).update(is_active=False)
        )
        _rebuild_search_index()

    return SyncReport(
        errors=[], created=created, updated=updated, deactivated=deactivated, wrote=True
    )
