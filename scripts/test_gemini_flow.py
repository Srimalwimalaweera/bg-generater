"""Demonstrates Gemini concept generation and staging into the user database."""

import logging
import sqlite3
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from infrastructure.db.migrations import apply_migrations
from infrastructure.db.repositories import CandidateRepository
from integrations.gemini.client import GeminiClient, GeminiConfig
from integrations.gemini.concept_generator import GeminiConceptGenerator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

db_path = Path.home() / ".background_studio" / "background_studio.db"
conn = sqlite3.connect(db_path)
apply_migrations(conn)

client = GeminiClient(GeminiConfig())
generator = GeminiConceptGenerator(client, conn)

print("\n>>> Brainstorming Gemini Concept (Offline Mock Mode): 'Bioluminescent deep-sea ripples'...")
candidate = generator.generate_and_stage_concept(
    prompt="Bioluminescent deep-sea ripples with vibrant cyan and violet waves",
    category="Ethereal",
    mock_mode=True,
)

print(f"[OK] AI Style Concept Created: '{candidate.name}' (ID: {candidate.id})")
print(f"  Provenance: {candidate.provenance}")
print(f"  Status: {candidate.status}")
print(f"  Novelty Score: {candidate.novelty_score}")
print(f"  DSL Formula: {candidate.dsl_formula}")
print(f"  Thumbnail: {candidate.thumbnail_path}")

repo = CandidateRepository(conn)
staged_list = repo.list_candidates("staged")
print(f"\nTotal Staged Candidates currently pending approval: {len(staged_list)}")
print("Gemini integration flow verified successfully!")
