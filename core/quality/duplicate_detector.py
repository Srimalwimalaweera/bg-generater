"""Perceptual hash duplicate and near-duplicate detector for Background Studio.

Uses 64-bit pHash, dHash, and colorhash via imagehash library to detect and
reject visual duplicates within the current batch and across generation history.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import imagehash
import numpy as np
from PIL import Image


@dataclass
class HashSignature:
    phash: str
    dhash: str
    colorhash: str


@dataclass
class DuplicateCheckResult:
    is_duplicate: bool
    is_near_duplicate: bool
    min_hamming_distance: int
    matched_item_id: Optional[str] = None
    similarity_score: float = 0.0  # [0, 1]


class DuplicateDetector:
    """Manages perceptual duplicate detection against batch cache and SQLite history."""

    DUPLICATE_HAMMING_THRESHOLD: int = 4       # Reject: nearly identical
    NEAR_DUPLICATE_THRESHOLD: int = 8          # Flag: high similarity

    def __init__(self, db_conn: Optional[sqlite3.Connection] = None):
        self._db_conn = db_conn
        self._batch_signatures: Dict[str, HashSignature] = {}

    def compute_signature(self, image_array: np.ndarray) -> HashSignature:
        """Computes 64-bit perceptual hashes from uint8 RGB array."""
        pil_img = Image.fromarray(image_array)
        phash_val = str(imagehash.phash(pil_img))
        dhash_val = str(imagehash.dhash(pil_img))
        colorhash_val = str(imagehash.colorhash(pil_img))
        return HashSignature(phash=phash_val, dhash=dhash_val, colorhash=colorhash_val)

    def check_duplicate(
        self,
        signature: HashSignature,
        current_batch_signatures: Optional[List[HashSignature]] = None,
    ) -> DuplicateCheckResult:
        """Evaluates perceptual distance against batch and historical records."""
        sig_phash = imagehash.hex_to_hash(signature.phash)
        min_distance = 64
        matched_id = None

        # 1. Compare against current batch
        if current_batch_signatures:
            for other_sig in current_batch_signatures:
                other_phash = imagehash.hex_to_hash(other_sig.phash)
                dist = sig_phash - other_phash
                if dist < min_distance:
                    min_distance = dist
                    matched_id = "current_batch"

        # 2. Compare against SQLite history if connected
        if self._db_conn:
            cursor = self._db_conn.cursor()
            cursor.execute("SELECT id, phash FROM media_items WHERE phash IS NOT NULL LIMIT 500")
            for item_id, db_phash_hex in cursor.fetchall():
                try:
                    db_phash = imagehash.hex_to_hash(db_phash_hex)
                    dist = sig_phash - db_phash
                    if dist < min_distance:
                        min_distance = dist
                        matched_id = item_id
                except Exception:
                    continue

        is_duplicate = min_distance <= self.DUPLICATE_HAMMING_THRESHOLD
        is_near_dup = min_distance <= self.NEAR_DUPLICATE_THRESHOLD
        similarity = max(0.0, 1.0 - (min_distance / 64.0))

        return DuplicateCheckResult(
            is_duplicate=is_duplicate,
            is_near_duplicate=is_near_dup,
            min_hamming_distance=min_distance,
            matched_item_id=matched_id,
            similarity_score=similarity,
        )

    def register_batch_item(self, item_id: str, signature: HashSignature) -> None:
        self._batch_signatures[item_id] = signature
