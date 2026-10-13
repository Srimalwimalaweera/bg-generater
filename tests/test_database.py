"""Tests for database migrations, schema, and repository operations."""

import sqlite3
import pytest
from infrastructure.db.migrations import apply_migrations
from infrastructure.db.repositories import SettingsRepository, StyleRepository
from core.styles.registry import seed_database_catalog


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    apply_migrations(conn)
    seed_database_catalog(conn)
    yield conn
    conn.close()


def test_database_migrations_and_seeding(memory_db):
    repo = StyleRepository(memory_db)
    counts = repo.get_counts()
    assert counts["all"] >= 8
    assert counts["video"] >= 7
    assert counts["image"] >= 8


def test_style_repository_listing_and_filtering(memory_db):
    repo = StyleRepository(memory_db)
    # Test media filter
    videos = repo.list_styles(media_type="video")
    assert len(videos) >= 7
    for v in videos:
        assert v["media_type"] in ("video", "both")

    # Test category filter
    gradients = repo.list_styles(category="Gradients")
    assert len(gradients) >= 2
    for g in gradients:
        assert g["category"] == "Gradients"

    # Test search query
    aurora = repo.list_styles(search_query="Aurora")
    assert len(aurora) == 1
    assert aurora[0]["id"] == "aurora_borealis"


def test_toggle_favorite(memory_db):
    repo = StyleRepository(memory_db)
    style_id = "aurora_borealis"
    # Initially not favorite
    style = repo.get_style(style_id)
    assert style["is_favorite"] == 0

    # Toggle to favorite
    new_fav = repo.toggle_favorite(style_id)
    assert new_fav is True
    style = repo.get_style(style_id)
    assert style["is_favorite"] == 1

    # Toggle back
    new_fav = repo.toggle_favorite(style_id)
    assert new_fav is False
    style = repo.get_style(style_id)
    assert style["is_favorite"] == 0


def test_settings_repository(memory_db):
    settings = SettingsRepository(memory_db)
    settings.set("render_mode", "auto")
    settings.set("max_threads", 4)

    assert settings.get("render_mode") == "auto"
    assert settings.get("max_threads") == 4
    assert settings.get("non_existent_key", default="default_val") == "default_val"
