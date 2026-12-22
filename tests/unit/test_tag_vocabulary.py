"""Specs for the tag controlled-vocabulary loader (a config trust boundary).

Untrusted YAML enters here, so the specs focus on the edges: duplicates, bad
casing, hierarchy, and wrong shape must all fail with a precise, quotable error.
"""

from pathlib import Path

import pytest
from django.conf import settings

from blog.tags import (
    TagVocabularyError,
    derive_tag_name,
    load_tag_definitions,
    load_tag_vocabulary,
)


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "tags.yml"
    path.write_text(body, encoding="utf-8")
    return path


class DescribeLoadTagVocabulary:
    def it_loads_a_flat_list_of_slugs(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "tags:\n  - python\n  - django\n")
        assert load_tag_vocabulary(path) == ("python", "django")

    def it_accepts_an_empty_vocabulary(self, tmp_path: Path) -> None:
        assert load_tag_vocabulary(_write(tmp_path, "tags: []\n")) == ()

    def it_rejects_duplicate_slugs(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "tags:\n  - python\n  - python\n")
        with pytest.raises(TagVocabularyError, match=r"[Dd]uplicate"):
            load_tag_vocabulary(path)

    def it_rejects_non_lowercase_hyphenated_slugs(self, tmp_path: Path) -> None:
        with pytest.raises(TagVocabularyError):
            load_tag_vocabulary(_write(tmp_path, "tags:\n  - Python\n"))

    def it_rejects_hierarchical_slugs(self, tmp_path: Path) -> None:
        with pytest.raises(TagVocabularyError):
            load_tag_vocabulary(_write(tmp_path, "tags:\n  - tech/python\n"))

    def it_rejects_a_file_without_a_tags_key(self, tmp_path: Path) -> None:
        with pytest.raises(TagVocabularyError):
            load_tag_vocabulary(_write(tmp_path, "categories:\n  - python\n"))


class DescribeDeriveTagName:
    def it_titlecases_a_single_word(self) -> None:
        assert derive_tag_name("python") == "Python"

    def it_titlecases_a_hyphenated_slug(self) -> None:
        assert derive_tag_name("ports-and-adapters") == "Ports And Adapters"


_THEME = "  - slug: complex-systems\n    theme: true\n    description: Systems thinking.\n"


class DescribeTagDefinitions:
    def it_loads_a_described_theme_alongside_bare_slugs(self, tmp_path: Path) -> None:
        theme, plain = load_tag_definitions(_write(tmp_path, f"tags:\n{_THEME}  - python\n"))
        assert (theme.slug, theme.theme, theme.description) == (
            "complex-systems",
            True,
            "Systems thinking.",
        )
        assert (plain.slug, plain.theme, plain.description) == ("python", False, "")

    def it_yields_the_same_slugs_through_the_vocabulary_loader(self, tmp_path: Path) -> None:
        path = _write(tmp_path, f"tags:\n{_THEME}  - python\n")
        assert load_tag_vocabulary(path) == ("complex-systems", "python")

    def it_labels_a_tag_with_its_name_or_its_slug_in_sentence_case(self, tmp_path: Path) -> None:
        named, plain = load_tag_definitions(
            _write(
                tmp_path, "tags:\n  - slug: ai-native\n    name: AI-native\n  - complex-systems\n"
            )
        )
        assert named.label == "AI-native"
        assert plain.label == "Complex systems"

    def it_rejects_a_theme_without_a_description(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "tags:\n  - slug: complex-systems\n    theme: true\n")
        with pytest.raises(TagVocabularyError, match="description"):
            load_tag_definitions(path)

    def it_rejects_a_theme_whose_description_is_only_whitespace(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path, "tags:\n  - slug: complex-systems\n    theme: true\n    description: '  '\n"
        )
        with pytest.raises(TagVocabularyError, match="description"):
            load_tag_definitions(path)

    def it_rejects_an_unknown_key(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "tags:\n  - slug: python\n    parent: languages\n")
        with pytest.raises(TagVocabularyError):
            load_tag_definitions(path)

    def it_rejects_a_mapping_without_a_slug(self, tmp_path: Path) -> None:
        with pytest.raises(TagVocabularyError):
            load_tag_definitions(_write(tmp_path, "tags:\n  - description: Orphan.\n"))

    def it_rejects_a_badly_formed_slug_in_a_mapping(self, tmp_path: Path) -> None:
        with pytest.raises(TagVocabularyError, match="lowercase"):
            load_tag_definitions(_write(tmp_path, "tags:\n  - slug: Complex Systems\n"))

    def it_rejects_a_duplicate_across_the_two_forms(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "tags:\n  - python\n  - slug: python\n")
        with pytest.raises(TagVocabularyError, match=r"[Dd]uplicate"):
            load_tag_definitions(path)

    def it_rejects_an_overlong_description(self, tmp_path: Path) -> None:
        path = _write(tmp_path, f"tags:\n  - slug: python\n    description: {'x' * 201}\n")
        with pytest.raises(TagVocabularyError):
            load_tag_definitions(path)


class DescribeCommittedVocabulary:
    THEMES = frozenset(
        {
            "safety-engineering",
            "reliability-engineering",
            "resilience-engineering",
            "complex-systems",
            "platform-engineering",
            "ai-native-engineering",
        }
    )

    def it_marks_exactly_the_six_research_themes(self) -> None:
        definitions = load_tag_definitions(settings.TAG_VOCABULARY_PATH)
        assert {d.slug for d in definitions if d.theme} == self.THEMES

    def it_keeps_the_tags_that_predate_the_themes(self) -> None:
        # These are public URLs under /tags/; dropping one breaks links.
        slugs = set(load_tag_vocabulary(settings.TAG_VOCABULARY_PATH))
        assert {"python", "django", "software-engineering", "ports-and-adapters"} <= slugs
