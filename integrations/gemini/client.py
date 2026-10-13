"""Gemini API client for structured declarative style concept synthesis.

Enforces MASTER_SPEC §44, §45 and AGENTS.md §2.3:
- 100% offline first: Application functions completely without API key or internet.
- Zero arbitrary code execution: Requests strict JSON schema; parses via SafeDSLEvaluator.
- Output always routed to staged candidate queue for user review and approval.
"""

from __future__ import annotations

import json
import logging
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional

from core.discovery.safe_dsl import SafeDSLEvaluator, SecurityValidationError

logger = logging.getLogger(__name__)


class GeminiClientError(Exception):
    """Base exception for Gemini client interactions."""
    pass


class GeminiOfflineError(GeminiClientError):
    """Raised when Gemini operation is attempted without an API key."""
    pass


@dataclass
class GeminiConfig:
    api_key: Optional[str] = None
    model_name: str = "gemini-1.5-flash"
    timeout_seconds: float = 15.0


class GeminiClient:
    """Manages secure JSON prompt transactions with the Gemini REST API."""

    VALID_BASE_GENERATORS = [
        "aurora_borealis", "mesh_gradient", "wave_ribbons",
        "geometric_voronoi", "organic_blobs", "nebula_flow",
        "conic_prism", "fractal_tendrils", "bokeh_light",
        "minimal_horizon", "line_art", "abstract_3d"
    ]

    SYSTEM_PROMPT = """You are a procedural mathematical background design synthesizer.
Your task is to translate artistic style requests into declarative mathematical parameters.
You MUST output ONLY a valid JSON object with EXACTLY this structure:
{
  "name": "Creative 2-3 word Title",
  "category": "Abstract",
  "family": "waves",
  "description": "Short commercial stock description",
  "base_generator_id": "wave_ribbons",
  "parameters": {
    "scale": 1.5,
    "complexity": 3,
    "warp_factor": 0.5,
    "speed": 1.0,
    "saturation": 1.2
  },
  "dsl_formula": "sin(2 * pi * t + x * 3.0) * cos(y * 3.0) * 0.5 + 0.5"
}

CRITICAL RULES:
1. base_generator_id MUST be one of: aurora_borealis, mesh_gradient, wave_ribbons, geometric_voronoi, organic_blobs, nebula_flow, conic_prism, fractal_tendrils, bokeh_light, minimal_horizon, line_art, abstract_3d.
2. dsl_formula MUST be a pure mathematical formula using ONLY allowed operators: sin, cos, tan, exp, log, sqrt, abs, min, max, clamp, lerp, step, smoothstep, noise2d, fbm, pi, x, y, t.
3. NEVER write executable Python code, function defs, imports, or statements. Output ONLY declarative JSON data.
"""

    def __init__(self, config: Optional[GeminiConfig] = None):
        self.config = config or GeminiConfig()
        if not self.config.api_key:
            self.config.api_key = os.environ.get("GEMINI_API_KEY")

    def is_available(self) -> bool:
        """Returns True if a non-empty API key is configured."""
        return bool(self.config.api_key and len(self.config.api_key.strip()) > 5)

    def generate_style_concept(
        self,
        prompt: str,
        category: Optional[str] = None,
        mock_mode: bool = False,
    ) -> Dict[str, Any]:
        """Synthesizes a declarative procedural style definition from user description."""
        if mock_mode or not self.is_available():
            return self._generate_offline_mock(prompt, category)

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.config.model_name}:generateContent?key={self.config.api_key}"
        )

        user_content = f"User Concept Request: {prompt}"
        if category:
            user_content += f"\nTarget Category: {category}"

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self.SYSTEM_PROMPT},
                        {"text": user_content},
                    ]
                }
            ],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.7,
            },
        }

        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as response:
                resp_data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            error_body = e.read().decode(errors="replace") if hasattr(e, "read") else ""
            raise GeminiClientError(f"Gemini API HTTP Error {e.code}: {e.reason} - {error_body}")
        except urllib.error.URLError as e:
            raise GeminiClientError(f"Gemini Connection Failed: {e.reason}")
        except Exception as e:
            raise GeminiClientError(f"Unexpected error communicating with Gemini API: {e}")

        # Parse text from candidates
        try:
            candidates = resp_data.get("candidates", [])
            if not candidates:
                raise GeminiClientError("No content candidates returned by Gemini.")
            text_json = candidates[0]["content"]["parts"][0]["text"]
            concept_dict = json.loads(text_json)
        except Exception as e:
            raise GeminiClientError(f"Failed to parse structured JSON from Gemini response: {e}")

        return self._sanitize_and_validate_concept(concept_dict)

    def _sanitize_and_validate_concept(self, concept: Dict[str, Any]) -> Dict[str, Any]:
        """Validates schema conformance and compiles the safe math DSL formula."""
        name = str(concept.get("name", "AI Concept Style")).strip()
        category = str(concept.get("category", "Abstract")).strip()
        family = str(concept.get("family", "waves")).strip()
        desc = str(concept.get("description", "AI-assisted procedural style concept.")).strip()

        base_id = str(concept.get("base_generator_id", "wave_ribbons")).strip()
        if base_id not in self.VALID_BASE_GENERATORS:
            base_id = "wave_ribbons"

        params = concept.get("parameters", {})
        if not isinstance(params, dict):
            params = {"scale": 1.5, "complexity": 3}

        dsl = str(concept.get("dsl_formula", "sin(2 * pi * t + x * 2.0) * 0.5 + 0.5")).strip()

        # Strict security validation: compile via SafeDSLEvaluator
        try:
            evaluator = SafeDSLEvaluator(dsl)
            # Dry run evaluation with synthetic scalar inputs
            evaluator.evaluate({"x": 0.5, "y": 0.5, "t": 0.0})
        except SecurityValidationError as e:
            logger.warning(f"Gemini suggested unallowlisted DSL '{dsl}': {e}. Falling back to safe harmonic default.")
            dsl = "sin(2 * pi * t + x * 3.0) * cos(y * 3.0) * 0.5 + 0.5"

        return {
            "name": name,
            "category": category,
            "family": family,
            "description": desc,
            "base_generator_id": base_id,
            "parameters": params,
            "dsl_formula": dsl,
        }

    def _generate_offline_mock(self, prompt: str, category: Optional[str] = None) -> Dict[str, Any]:
        """Provides an offline mock concept for testing and when API key is unavailable."""
        words = [w.capitalize() for w in re.findall(r"\b\w+\b", prompt) if len(w) > 3]
        title_prefix = " ".join(words[:2]) if words else "Ethereal"

        return {
            "name": f"{title_prefix} Synthesis",
            "category": category or "Abstract",
            "family": "waves",
            "description": f"Procedural design synthesized from concept '{prompt}'.",
            "base_generator_id": "wave_ribbons",
            "parameters": {
                "scale": 1.75,
                "complexity": 4,
                "warp_factor": 0.6,
                "speed": 1.0,
                "saturation": 1.25,
            },
            "dsl_formula": "sin(2 * pi * t + x * 3.0) * cos(y * 3.0) * 0.5 + 0.5",
        }
