# ADR-0007: A research theme's page is its tag page

- Status: Accepted
- Date: 2026-12-22

## Context

ADR-0006 added six research themes to the tag vocabulary and stopped there:
nothing on the site told a theme from any other tag. The site now needs a
research section a visitor can browse by subject, with an authored
introduction for each theme and whatever has been published under it.

The constraints are the usual ones: Markdown in git is the source of truth,
the database is a projection, and there is no client-side script. A new model
or a second set of routes needed a reason.

## Decision

1. **`/research` lists the themes** in `tags.yml` order, each with its
   description. A theme is linked only if its page exists.
2. **A theme's page is `/tags/<slug>`**, the URL it already had. For a theme,
   that page shows the name and description from `tags.yml`, the authored
   introduction, then the published posts carrying the tag, grouped by `kind`
   under a heading per kind. A kind with no posts gets no heading. Other tags
   keep the page they had.
3. **The introduction is an ordinary content file**,
   `content/research-<slug>.md`, with the reserved slug `research-<slug>`. It
   goes through the same lint, render and sanitise steps as a post and is
   excluded from the stream, feed, archive, search, tag counts and sitemap the
   way `now`, `about` and `home` are. Its `status` works as it does anywhere:
   a draft introduction is not shown.
4. **Open questions are a section of the introduction's body**, written as
   Markdown. **Related themes are the introduction's `tags`.** The page links
   a related theme only if that theme has a page, so the list cannot hold a
   dead link, and the linter already rejects a tag outside the vocabulary.
5. **A theme page exists** when a published post carries the tag or the
   introduction is published. Otherwise it is 404 and absent from the sitemap,
   as ADR-0006 decided. The sitemap lists exactly the tag pages that answer.
6. `tags.yml` entries gain an optional `name`, for a slug that reads badly as
   one (`ai-native-engineering`).

No model, migration, dependency or new URL shape beyond `/research`.

## Consequences

- The theme slugs are written twice: flagged in `tags.yml`, and listed in
  `blog/enums.py` so the reserved slugs are known to the pure modules without
  reading a file. `blog/research.py` compares the two at import and refuses to
  start if they differ, so they cannot drift silently.
- `tags.yml` is now read by the web process at startup, not only by the sync.
  A missing or malformed file stops the process with a clear error.
- Using an introduction's `tags` for related themes gives the field a second
  meaning on those six files. It is documented in `tags.yml`. The alternative
  was a new frontmatter key on every kind of post.
- A slug beginning `research-` is not reserved in general; only the six
  introduction slugs are.
- Theme pages are not paginated. They list titles and dates, like the archive,
  and will need revisiting if a theme collects hundreds of posts.
- The excerpt shown in the stream, the feed summary and the meta description
  is now derived from the rendered first paragraph, so Markdown markers do not
  show, and a long one is cut at a sentence end. There is still no way to
  author a summary by hand.
