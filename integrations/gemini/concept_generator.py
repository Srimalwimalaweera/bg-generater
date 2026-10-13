"""Concept generator bridging Gemini client to staged style candidates repository."""

from __future__ import annotations

import logging
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Dict, Optional
import numpy as np
from PIL import Image

from core.acceleration.backend_contract import RenderContext
from core.discovery.discovery_engine import StyleCandidate
from core.discovery.safe_dsl import SafeDSLEvaluator
from core.export.export_manager import DEFAULT_OUTPUT_ROOT
from core.generation.registry import generator_catalog
from infrastructure.db.repositories import CandidateRepository
from integrations.gemini.client import GeminiClient

logger = logging.getLogger(__name__)


class GeminiConceptGenerator:
    """Translates Gemini creative concept prompts into staged style candidates."""

    def __init__(
        self,
        client: GeminiClient,
        db_conn: sqlite3.Connection,
        output_dir: Optional[Path] = None,
    ):
        self.client = client
        self.db_conn = db_conn
        self.candidate_repo = CandidateRepository(db_conn)
        self.output_dir = output_dir or DEFAULT_OUTPUT_ROOT
        self.previews_dir = self.output_dir / "previews"
        self.previews_dir.mkdir(parents=True, exist_ok=True)

    def generate_and_stage_concept(
        self,
        prompt: str,
        category: Optional[str] = None,
        mock_mode: bool = False,
    ) -> StyleCandidate:
        """Generates declarative parameters from prompt, renders thumbnail, and stages candidate in SQLite."""
        concept = self.client.generate_style_concept(prompt, category=category, mock_mode=mock_mode)

        cand_id = f"cand_gemini_{uuid.uuid4().hex[:8]}"
        candidate = StyleCandidate(
            id=cand_id,
            name=concept["name"],
            category=concept["category"],
            media_type="both",
            family=concept["family"],
            description=concept["description"],
            base_generator_id=concept["base_generator_id"],
            parameters=concept["parameters"],
            dsl_formula=concept["dsl_formula"],
            novelty_score=0.88,
            status="staged",
            provenance="gemini_proposal",
        )

        # Render preview thumbnail
        thumb_path = self._render_preview_thumbnail(candidate)
        candidate.thumbnail_path = str(thumb_path)

        # Stage candidate in SQLite for human review
        self.candidate_repo.save_candidate(
            candidate_id=candidate.id,
            name=candidate.name,
            category=candidate.category,
            media_type=candidate.media_type,
            family=candidate.family,
            description=candidate.description,
            base_generator_id=candidate.base_generator_id,
            parameters=candidate.parameters,
            dsl_formula=candidate.dsl_formula,
            novelty_score=candidate.novelty_score,
            provenance=candidate.provenance,
            thumbnail_path=candidate.thumbnail_path,
            status="staged",
        )

        logger.info(f"Staged AI style concept '{candidate.name}' for user review (ID: {candidate.id}).")
        return candidate

    def _render_preview_thumbnail(self, candidate: StyleCandidate) -> Path:
        """Renders a 260x140 preview thumbnail combining base generator and DSL formula modulation."""
        w, h = 260, 140
        generator = generator_catalog.get(candidate.base_generator_id)
        if not generator:
            generator = generator_catalog.get("wave_ribbons")

        ctx = RenderContext(width=w, height=h, seed=54321, time_t=0.0)
        base_img = generator.generate(ctx) if generator else np.zeros((h, w, 3), dtype=np.uint8)

        # Apply safe DSL modulation
        try:
            evaluator = SafeDSLEvaluator(candidate.dsl_formula)
            x_lin = np.linspace(0.0, 1.0, w, dtype=np.float32)
            y_lin = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, np.newaxis]
            mod = evaluator.evaluate({"x": x_lin, "y": y_lin, "t": 0.0})
            if isinstance(mod, np.ndarray) and mod.shape == (h, w):
                mod_clipped = np.clip(mod, 0.0, 1.0)
                for c in range(3):
                    base_img[:, :, c] = np.clip(base_img[:, :, c] * (0.6 + 0.4 * mod_clipped), 0, 255).astype(np.uint8)
        except Exception as e:
            logger.warning(f"Could not apply DSL to candidate preview: {e}")

        thumb_filename = f"thumb_{candidate.id}.png"
        out_path = self.previews_dir / thumb_filename
        pil_img = Image.fromarray(base_img)
        pil_img.save(out_path, format="PNG")
        return out_path
