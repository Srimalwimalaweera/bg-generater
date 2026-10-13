"""Test suite validating procedural style discovery, mutation, crossover, and candidate publishing."""

import sqlite3
from pathlib import Path
import pytest

from core.discovery.discovery_engine import StyleCandidate, StyleDiscoveryEngine
from core.discovery.safe_dsl import SafeDSLEvaluator
from core.styles.registry import seed_database_catalog
from infrastructure.db.migrations import apply_migrations
from infrastructure.db.repositories import CandidateRepository, StyleRepository


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    apply_migrations(conn)
    seed_database_catalog(conn)
    return conn


def test_style_discovery_batch_synthesis(tmp_path, memory_db):
    """Verifies that discovery engine generates novel candidates with rendered thumbnails and valid DSL."""
    engine = StyleDiscoveryEngine(memory_db, output_dir=tmp_path)
    candidates = engine.discover_batch(count=3, mode="mixed")

    assert len(candidates) == 3

    for cand in candidates:
        assert cand.id.startswith("cand_")
        assert len(cand.name) > 3
        assert 0.1 <= cand.novelty_score <= 1.0
        assert cand.status == "staged"
        assert cand.provenance in ("procedural_discovery", "mutation", "crossover")

        # Thumbnail must exist on disk
        assert cand.thumbnail_path is not None
        assert Path(cand.thumbnail_path).exists()

        # DSL formula must pass security inspection and evaluate
        evaluator = SafeDSLEvaluator(cand.dsl_formula)
        result = evaluator.evaluate({"x": 0.5, "y": 0.5, "t": 0.0})
        assert result is not None

    # Verify SQLite persistence in style_candidates
    repo = CandidateRepository(memory_db)
    staged = repo.list_candidates("staged")
    assert len(staged) == 3


def test_candidate_approval_and_publishing(tmp_path, memory_db):
    """Verifies candidate approval publishes style to styles table and increments live counts."""
    style_repo = StyleRepository(memory_db)
    initial_counts = style_repo.get_counts()

    engine = StyleDiscoveryEngine(memory_db, output_dir=tmp_path)
    candidates = engine.discover_batch(count=1, mode="synthesis")
    cand = candidates[0]

    candidate_repo = CandidateRepository(memory_db)
    success = candidate_repo.approve_candidate(cand.id)
    assert success is True

    # Candidate status must now be published
    staged_list = candidate_repo.list_candidates("staged")
    assert len(staged_list) == 0

    published_list = candidate_repo.list_candidates("published")
    assert len(published_list) == 1
    assert published_list[0]["id"] == cand.id

    # Must now exist in main styles table
    styles = style_repo.list_styles()
    matching = [s for s in styles if s["id"] == cand.id]
    assert len(matching) == 1
    assert matching[0]["name"] == cand.name
    assert matching[0]["is_builtin"] == 0

    # Live count must have increased
    new_counts = style_repo.get_counts()
    assert new_counts["all"] == initial_counts["all"] + 1


def test_candidate_rejection(tmp_path, memory_db):
    """Verifies that rejected candidates are marked rejected and never added to styles table."""
    style_repo = StyleRepository(memory_db)
    initial_counts = style_repo.get_counts()

    engine = StyleDiscoveryEngine(memory_db, output_dir=tmp_path)
    candidates = engine.discover_batch(count=1, mode="synthesis")
    cand = candidates[0]

    candidate_repo = CandidateRepository(memory_db)
    success = candidate_repo.reject_candidate(cand.id)
    assert success is True

    rejected_list = candidate_repo.list_candidates("rejected")
    assert len(rejected_list) == 1
    assert rejected_list[0]["id"] == cand.id

    # Must NOT exist in main styles table
    styles = style_repo.list_styles()
    matching = [s for s in styles if s["id"] == cand.id]
    assert len(matching) == 0

    # Counts must be unchanged
    assert style_repo.get_counts()["all"] == initial_counts["all"]


def test_mutation_and_crossover_operators(tmp_path, memory_db):
    """Validates that mutation and crossover produce valid non-empty offspring."""
    engine = StyleDiscoveryEngine(memory_db, output_dir=tmp_path)
    style_repo = StyleRepository(memory_db)
    all_styles = style_repo.list_styles()

    # Mutation test
    parent = all_styles[0]
    mutant = engine._mutate_style(parent)
    assert mutant.provenance == "mutation"
    assert "Mutated" in mutant.name
    assert mutant.parameters is not None

    # Crossover test
    p1, p2 = all_styles[0], all_styles[1]
    child = engine._crossover_styles(p1, p2)
    assert child.provenance == "crossover"
    assert child.parameters is not None
    assert child.dsl_formula.startswith("lerp")
