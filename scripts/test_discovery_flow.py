"""Demonstrates and verifies procedural style discovery, safe DSL, and staging in the user database."""

import logging
import sqlite3
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.discovery.discovery_engine import StyleDiscoveryEngine
from infrastructure.db.migrations import apply_migrations
from infrastructure.db.repositories import CandidateRepository, StyleRepository

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

db_path = Path.home() / ".background_studio" / "background_studio.db"
conn = sqlite3.connect(db_path)
apply_migrations(conn)

engine = StyleDiscoveryEngine(conn)
cand_repo = CandidateRepository(conn)
style_repo = StyleRepository(conn)

initial_counts = style_repo.get_counts()
print(f"\n[Initial Style Counts] All: {initial_counts['all']}, Video: {initial_counts['video']}, Image: {initial_counts['image']}")

print("\n>>> Running Style Discovery Batch (Synthesizing 4 novel candidates)...")
candidates = engine.discover_batch(count=4, mode="mixed")

for idx, c in enumerate(candidates, 1):
    print(f"  [{idx}] {c.name} | Category: {c.category} | Novelty: {c.novelty_score:.2f} | Formula: {c.dsl_formula}")

# Approve the first candidate
best_cand = candidates[0]
print(f"\n>>> Approving Candidate '{best_cand.name}' to main catalog...")
success = cand_repo.approve_candidate(best_cand.id)
assert success is True

new_counts = style_repo.get_counts()
print(f"[Updated Style Counts] All: {new_counts['all']}, Video: {new_counts['video']}, Image: {new_counts['image']}")
assert new_counts["all"] == initial_counts["all"] + 1

cand_counts = cand_repo.get_counts()
print(f"[Candidate Pool] Staged: {cand_counts['staged']}, Published: {cand_counts['published']}, Rejected: {cand_counts['rejected']}")
print("\nDiscovery pipeline verified successfully!")
