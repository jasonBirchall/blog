"""Tag controlled-vocabulary loader.

`tags.yml` is a flat list of tags: the only ones a post may use. An entry is a
bare slug or a small mapping that adds a description and marks a research
theme. This module parses and validates it at the boundary (parse, don't
validate) and is pure Python so the content linter and sync command can reuse it
without Django.
"""

import re
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

_Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
_Name = Annotated[str, StringConstraints(strip_whitespace=True, max_length=50)]


class TagVocabularyError(Exception):
    """Raised when tags.yml is malformed. The message is meant to be quotable."""


class TagDefinition(BaseModel):
    """One vocabulary entry. `theme` marks a canonical research theme."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    slug: str
    # Only needed where the slug does not read well as a name ("ai-native").
    name: _Name = ""
    description: _Description = ""
    theme: bool = False

    @property
    def label(self) -> str:
        """The name to show a reader: `name`, or the slug in sentence case."""
        return self.name or self.slug.replace("-", " ").capitalize()


class _TagFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tags: list[str | TagDefinition]


def load_tag_definitions(path: Path) -> tuple[TagDefinition, ...]:
    """Parse tags.yml and return the ordered, unique, validated entries."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        parsed = _TagFile.model_validate(raw)
    except ValidationError as exc:
        raise TagVocabularyError(
            f"tags.yml must hold a flat list of slugs or slug/name/description/theme "
            f"mappings under 'tags': {exc}"
        ) from exc

    definitions = tuple(
        entry if isinstance(entry, TagDefinition) else TagDefinition(slug=entry)
        for entry in parsed.tags
    )
    seen: set[str] = set()
    for definition in definitions:
        slug = definition.slug
        if not SLUG_PATTERN.match(slug):
            raise TagVocabularyError(f"Tag slug must be lowercase and hyphenated: {slug!r}")
        if slug in seen:
            raise TagVocabularyError(f"Duplicate tag slug: {slug!r}")
        if definition.theme and not definition.description:
            raise TagVocabularyError(f"Theme tag needs a description: {slug!r}")
        seen.add(slug)
    return definitions


def load_tag_vocabulary(path: Path) -> tuple[str, ...]:
    """The slugs alone, which is all the linter and sync need."""
    return tuple(definition.slug for definition in load_tag_definitions(path))


def derive_tag_name(slug: str) -> str:
    """Human-readable display name for a slug (no name is stored in tags.yml)."""
    return slug.replace("-", " ").title()
