from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from blog.enums import RESERVED_SLUGS, Kind, Status, theme_intro_slug
from blog.models import Post, Tag
from blog.research import THEMES, themes_with_pages
from blog.search import search_posts
from blog.tags import TagDefinition

_PAGE_SIZE = 20
_PUBLISHED = Q(is_active=True, status=Status.PUBLISHED.value)
# Section headings on a theme page, in the order the sections appear.
_KIND_HEADINGS = {
    Kind.ESSAY: "Essays",
    Kind.NOTE: "Notes",
    Kind.TIL: "Today I learned",
    Kind.LINK: "Links",
    Kind.QUOTE: "Quotations",
}


def _published_posts():
    return Post.objects.filter(_PUBLISHED).exclude(slug__in=RESERVED_SLUGS).order_by("-date", "-id")


def home(request: HttpRequest) -> HttpResponse:
    page = Paginator(_published_posts(), _PAGE_SIZE).get_page(request.GET.get("page"))
    # The introduction is authored in content/home.md. Unlike /now and /about it
    # is optional: the stream must still render if the file is absent or a draft.
    intro = Post.objects.filter(_PUBLISHED, slug="home").first()
    return render(request, "home.html", {"page": page, "intro": intro})


def search(request: HttpRequest) -> HttpResponse:
    query = request.GET.get("q", "").strip()
    posts: list[Post] = []
    if query:
        ranked = [result.slug for result in search_posts(query, limit=50)]
        by_slug = Post.objects.filter(_PUBLISHED, slug__in=ranked).in_bulk(field_name="slug")
        posts = [by_slug[slug] for slug in ranked if slug in by_slug]
    page = Paginator(posts, _PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "search.html", {"query": query, "page": page})


def archive(request: HttpRequest) -> HttpResponse:
    # One ordered queryset; the template regroups it by year (no extra queries).
    return render(request, "archive.html", {"posts": _published_posts()})


def tag_index(request: HttpRequest) -> HttpResponse:
    # Exclude reserved slugs from the count too: _published_posts covers the
    # listing queries, but this annotation counts posts on its own path.
    published_for_tag = Q(posts__is_active=True, posts__status=Status.PUBLISHED.value) & ~Q(
        posts__slug__in=RESERVED_SLUGS
    )
    tags = (
        Tag.objects.annotate(count=Count("posts", filter=published_for_tag))
        .filter(count__gt=0)
        .order_by("-count", "slug")
    )
    return render(request, "tag_index.html", {"tags": tags})


def research(request: HttpRequest) -> HttpResponse:
    live = themes_with_pages()
    themes = [(theme, theme.slug in live) for theme in THEMES.values()]
    context = {
        "themes": themes,
        "meta_title": "Research",
        "meta_description": (
            "The subjects I study and write about, and what I have published under each."
        ),
    }
    return render(request, "research.html", context)


def _theme_detail(request: HttpRequest, theme: TagDefinition) -> HttpResponse:
    """A research theme's tag page: authored introduction, then what is published."""
    intro = Post.objects.filter(_PUBLISHED, slug=theme_intro_slug(theme.slug)).first()
    posts = list(_published_posts().filter(tags__slug=theme.slug))
    if intro is None and not posts:
        raise Http404("Nothing published under this theme")
    groups = [
        (heading, [post for post in posts if post.kind == kind])
        for kind, heading in _KIND_HEADINGS.items()
    ]
    related: list[tuple[TagDefinition, bool]] = []
    if intro is not None:
        # The introduction's own tags name its related themes. One without a
        # page yet is shown unlinked, so the list can never hold a dead link.
        live = themes_with_pages()
        related = [
            (THEMES[tag.slug], tag.slug in live)
            for tag in intro.tags.all()
            if tag.slug in THEMES and tag.slug != theme.slug
        ]
    context = {
        "theme": theme,
        "intro": intro,
        "groups": [group for group in groups if group[1]],
        "related": related,
        "meta_title": theme.label,
        "meta_description": theme.description,
    }
    return render(request, "theme_detail.html", context)


def tag_detail(request: HttpRequest, slug: str) -> HttpResponse:
    if slug in THEMES:
        return _theme_detail(request, THEMES[slug])
    tag = get_object_or_404(Tag, slug=slug)
    posts = _published_posts().filter(tags=tag)
    # A tag row can exist with nothing published under it (only drafts use it, or
    # its posts were retagged). The index and sitemap omit such tags; so must this.
    if not posts.exists():
        raise Http404("No published posts under this tag")
    page = Paginator(posts, _PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "tag_detail.html", {"tag": tag, "page": page})


def post_detail(request: HttpRequest, slug: str) -> HttpResponse:
    post = get_object_or_404(Post, slug=slug, is_active=True, status=Status.PUBLISHED.value)
    return render(request, "post_detail.html", {"post": post})


def now(request: HttpRequest) -> HttpResponse:
    # The page's existence is authored: 404 if content/now.md is absent or draft.
    post = get_object_or_404(Post, slug="now", is_active=True, status=Status.PUBLISHED.value)
    # Prose only, by decision: no activity telemetry on this page (ADR-0005).
    return render(request, "now.html", {"post": post})


def about(request: HttpRequest) -> HttpResponse:
    # As with now(), existence is authored: 404 if content/about.md is absent or
    # draft. The contact h-card lives in the template.
    post = get_object_or_404(Post, slug="about", is_active=True, status=Status.PUBLISHED.value)
    return render(request, "about.html", {"post": post})


def robots_txt(request: HttpRequest) -> HttpResponse:
    if settings.IS_PREVIEW:
        body = "User-agent: *\nDisallow: /\n"
    else:
        lines: list[str] = []
        for bot in settings.BLOCKED_BOTS:
            lines += [f"User-agent: {bot}", "Disallow: /", ""]
        lines += ["User-agent: *", "Disallow:", ""]
        lines.append(f"Sitemap: {request.scheme}://{request.get_host()}/sitemap.xml")
        body = "\n".join(lines) + "\n"
    return HttpResponse(body, content_type="text/plain; charset=utf-8")
