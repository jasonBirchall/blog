# ADR-0006: Research themes are flagged tags in the one flat vocabulary

- Status: Accepted; amended by [ADR-0007](0007-research-theme-pages.md), which
  gives themes a display name and a page and shows their descriptions
- Date: 2026-12-22

## Context

The site is becoming a research-informed engineering portfolio. It needs a small
set of canonical research themes that readers can navigate by today and that
later tooling (research discovery, drafting) can classify against.

The site already has a controlled vocabulary: `tags.yml`, a flat list of slugs.
The linter rejects any tag not in it, tags are created in the database only
when a published or draft post uses them, and the tag index lists only tags
with published posts. Until now the list held four tags and every essay carried
the same one, so tags distinguished nothing.

## Decision

**Themes are ordinary tags, marked in `tags.yml`. There is no second taxonomy.**

1. Six themes join the vocabulary: `safety-engineering`,
   `reliability-engineering`, `resilience-engineering`, `complex-systems`,
   `platform-engineering` and `ai-native-engineering`. Their definitions live
   in `tags.yml` and nowhere else.
2. A vocabulary entry may now be a mapping with a `description` and a
   `theme: true` flag, as well as a bare slug. A theme must have a description.
   `blog/tags.py` validates this; `load_tag_definitions` returns the full
   entries and `load_tag_vocabulary` still returns slugs, so the linter, the
   sync and frontmatter are unchanged.
3. Descriptions are **not** stored in the database or shown on the site. The
   `Tag` model has no field for them, and adding one is the first step of
   curated topic pages, which is separate work.
4. Posts are tagged for what they are substantially about. A post may carry
   several themes or none. The existing tags and their URLs stay.

`tags.yml` is the document for both audiences: its header comment tells an
author how to choose, and its entries are the machine-readable definitions.

## Consequences

- No migration, no new model, no new URL shape. `/tags/<slug>` and the tag
  index behave as before.
- A theme with nothing published under it has no page (404), no entry in the
  tag index and no line in the sitemap. `/tags/<slug>` used to render an empty
  page for a tag that only drafts used; it now returns 404 like the rest. Four
  of the six themes start that way, which is an honest picture of what has
  been published.
- Themes and technology tags are told apart only by the flag. Nothing on the
  site shows the difference yet.
- Display names are still derived by title-casing the slug, which gives
  "Ai Native Engineering". Templates show slugs, not names, so this is not
  visible; it will need a proper name when topic pages arrive.
- Slugs are public URLs. Renaming a theme breaks links, so the six names above
  are a commitment.
- Reversible: delete the flag and descriptions and the file is a flat list
  again.
