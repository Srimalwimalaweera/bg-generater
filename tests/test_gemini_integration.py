"""Test suite validating Gemini API client, offline fallback, safe DSL validation, and concept staging."""

import sqlite3
from pathlib import Path
import pytest

from core.discovery.safe_dsl import SafeDSLEvaluator
from core.styles.registry import seed_database_catalog
from infrastructure.db.migrations import apply_migrations
from infrastructure.db.repositories import CandidateRepository, StyleRepository
from integrations.gemini.client import GeminiClient, GeminiConfig
from integrations.gemini.concept_generator import GeminiConceptGenerator


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    apply_migrations(conn)
    seed_database_catalog(conn)
    return conn


def test_gemini_offline_mode_without_api_key():
    """Validates that GeminiClient seamlessly runs in offline mock mode when API key is unset."""
    client = GeminiClient(GeminiConfig(api_key=""))
    assert client.is_available() is False

    concept = client.generate_style_concept("Deep ocean luminescence", category="Ethereal", mock_mode=True)
    assert "name" in concept
    assert concept["category"] == "Ethereal"
    assert concept["base_generator_id"] in client.VALID_BASE_GENERATORS
    assert "dsl_formula" in concept

    # Verify formula evaluates safely
    evaluator = SafeDSLEvaluator(concept["dsl_formula"])
    val = evaluator.evaluate({"x": 0.5, "y": 0.5, "t": 0.0})
    assert val is not None


def test_gemini_concept_safe_dsl_validation():
    """Ensures untrusted or malicious DSL formulas in LLM responses fall back to safe harmonic default."""
    client = GeminiClient(GeminiConfig(api_key=""))

    # Malicious injection attempt in AI response
    malicious_concept = {
        "name": "Malicious Concept",
        "category": "Abstract",
        "family": "waves",
        "description": "Exploit attempt",
        "base_generator_id": "wave_ribbons",
        "parameters": {"scale": 1.0},
        "dsl_formula": "__import__('os').system('calc')",
    }

    sanitized = client._sanitize_and_validate_concept(malicious_concept)
    assert sanitized["name"] == "Malicious Concept"
    # Must have fallen back to safe formula
    assert "__import__" not in sanitized["dsl_formula"]
    assert "sin" in sanitized["dsl_formula"]

    # Verify that the sanitized formula compiles cleanly
    evaluator = SafeDSLEvaluator(sanitized["dsl_formula"])
    assert evaluator.evaluate({"x": 0.5, "y": 0.5, "t": 0.0}) is not None


def test_gemini_concept_generator_staging_workflow(tmp_path, memory_db):
    """Verifies that generated concepts are staged in SQLite with clear AI provenance and thumbnail."""
    client = GeminiClient(GeminiConfig(api_key=""))
    concept_gen = GeminiConceptGenerator(client, memory_db, output_dir=tmp_path)

    candidate = concept_gen.generate_and_stage_concept(
        prompt="Emerald aurora ribbons in misty mountain twilight",
        category="Ethereal",
        mock_mode=True,
    )

    assert candidate.id.startswith("cand_gemini_")
    assert candidate.provenance == "gemini_proposal"
    assert candidate.status == "staged"
    assert candidate.thumbnail_path is not None
    assert Path(candidate.thumbnail_path).exists()

    # Verify candidate is staged in SQLite
    cand_repo = CandidateRepository(memory_db)
    staged = cand_repo.list_candidates("staged")
    assert len(staged) == 1
    assert staged[0]["id"] == candidate.id
    assert staged[0]["provenance"] == "gemini_proposal"


def test_candidate_approval_preserves_provenance(tmp_path, memory_db):
    """Verifies human approval promotes staged AI candidate to published style collection."""
    client = GeminiClient(GeminiConfig(api_key=""))
    concept_gen = GeminiConceptGenerator(client, memory_db, output_dir=tmp_path)

    candidate = concept_gen.generate_and_stage_concept(
        prompt="Prismatic obsidian crystal refractions",
        category="Geometric",
        mock_mode=True,
    )

    cand_repo = CandidateRepository(memory_db)
    style_repo = StyleRepository(memory_db)
    initial_count = style_repo.get_counts()["all"]

    # Approve candidate
    assert cand_repo.approve_candidate(candidate.id) is True

    # Must be published and recorded in styles
    published = cand_repo.list_candidates("published")
    assert len(published) == 1
    assert published[0]["id"] == candidate.id

    new_count = style_repo.get_counts()["all"]
    assert new_count == initial_count + 1
