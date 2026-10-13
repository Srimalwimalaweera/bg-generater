"""Tests for declarative style schema and built-in catalog definitions."""

import pytest
from core.styles.registry import BUILTIN_STYLES
from core.styles.schema import MediaType, ParameterDefinition, StyleDefinition


def test_builtin_styles_conformance():
    """All built-in styles must strictly validate against the Pydantic schema."""
    assert len(BUILTIN_STYLES) >= 8

    style_ids = set()
    for style in BUILTIN_STYLES:
        assert isinstance(style, StyleDefinition)
        assert style.id not in style_ids, f"Duplicate style ID: {style.id}"
        style_ids.add(style.id)
        assert len(style.name) > 0
        assert style.media_type in (MediaType.IMAGE, MediaType.VIDEO, MediaType.BOTH)
        assert style.version == "1.0.0"
        assert style.default_seed > 0


def test_schema_serialization():
    style = BUILTIN_STYLES[0]
    data = style.model_dump()
    reconstituted = StyleDefinition.model_validate(data)
    assert reconstituted.id == style.id
    assert reconstituted.name == style.name
