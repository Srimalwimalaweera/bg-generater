"""Repository patterns for database interactions in Background Studio."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional


class StyleRepository:
    """Repository for managing procedural background styles."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def get_counts(self) -> Dict[str, int]:
        """Returns live independent counts for All Styles, Video Motion Styles, and Image Styles."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM styles")
        total_all = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM styles WHERE media_type IN ('video', 'both')")
        total_video = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM styles WHERE media_type IN ('image', 'both')")
        total_image = cursor.fetchone()[0]

        return {
            "all": total_all,
            "video": total_video,
            "image": total_image,
        }

    def list_styles(
        self,
        media_type: Optional[str] = None,
        category: Optional[str] = None,
        search_query: Optional[str] = None,
        favorites_only: bool = False,
        sort_by: str = "name_asc",
    ) -> List[Dict[str, Any]]:
        """Queries styles with filtering, searching, and sorting."""
        clauses = []
        params = []

        if media_type and media_type != "all":
            if media_type == "video":
                clauses.append("media_type IN ('video', 'both')")
            elif media_type == "image":
                clauses.append("media_type IN ('image', 'both')")

        if category and category != "All":
            clauses.append("category = ?")
            params.append(category)

        if favorites_only:
            clauses.append("is_favorite = 1")

        if search_query:
            clauses.append("(name LIKE ? OR description LIKE ? OR family LIKE ?)")
            wildcard = f"%{search_query.strip()}%"
            params.extend([wildcard, wildcard, wildcard])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        order_map = {
            "name_asc": "name ASC",
            "name_desc": "name DESC",
            "recent": "created_at DESC",
            "category": "category ASC, name ASC",
        }
        order_sql = order_map.get(sort_by, "name ASC")

        sql = f"SELECT * FROM styles {where_sql} ORDER BY {order_sql}"
        cursor = self._conn.cursor()
        cursor.execute(sql, params)

        rows = cursor.fetchall()
        columns = [col[0] for col in cursor.description] if cursor.description else []
        results = []
        for row in rows:
            if isinstance(row, sqlite3.Row):
                d = dict(row)
            else:
                d = dict(zip(columns, row))
            try:
                d["parameters"] = json.loads(d.get("parameters_json", "{}"))
            except Exception:
                d["parameters"] = {}
            results.append(d)
        return results

    def get_style(self, style_id: str) -> Optional[Dict[str, Any]]:
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM styles WHERE id = ?", (style_id,))
        row = cursor.fetchone()
        if not row:
            return None
        if isinstance(row, sqlite3.Row):
            d = dict(row)
        else:
            columns = [col[0] for col in cursor.description]
            d = dict(zip(columns, row))
        try:
            d["parameters"] = json.loads(d.get("parameters_json", "{}"))
        except Exception:
            d["parameters"] = {}
        return d

    def toggle_favorite(self, style_id: str) -> bool:
        """Toggles the favorite state of a style and returns the new value."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT is_favorite FROM styles WHERE id = ?", (style_id,))
        row = cursor.fetchone()
        if not row:
            return False
        new_val = 0 if row[0] == 1 else 1
        with self._conn:
            self._conn.execute(
                "UPDATE styles SET is_favorite = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (new_val, style_id),
            )
        return bool(new_val)

    def upsert_style(
        self,
        style_id: str,
        name: str,
        category: str,
        media_type: str,
        family: str,
        description: str,
        parameters: Dict[str, Any],
        thumbnail_path: Optional[str] = None,
        motion_preview_path: Optional[str] = None,
        is_builtin: bool = True,
        version: str = "1.0.0",
    ) -> None:
        params_json = json.dumps(parameters)
        sql = """
        INSERT INTO styles (id, name, category, media_type, family, description, is_builtin, version, parameters_json, thumbnail_path, motion_preview_path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name=excluded.name,
            category=excluded.category,
            media_type=excluded.media_type,
            family=excluded.family,
            description=excluded.description,
            parameters_json=excluded.parameters_json,
            thumbnail_path=COALESCE(excluded.thumbnail_path, styles.thumbnail_path),
            motion_preview_path=COALESCE(excluded.motion_preview_path, styles.motion_preview_path),
            updated_at=CURRENT_TIMESTAMP;
        """
        with self._conn:
            self._conn.execute(
                sql,
                (
                    style_id,
                    name,
                    category,
                    media_type,
                    family,
                    description,
                    1 if is_builtin else 0,
                    version,
                    params_json,
                    thumbnail_path,
                    motion_preview_path,
                ),
            )


class SettingsRepository:
    """Repository for persistent application configuration."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def get(self, key: str, default: Any = None) -> Any:
        cursor = self._conn.cursor()
        cursor.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        if not row:
            return default
        try:
            return json.loads(row[0])
        except Exception:
            return row[0]

    def set(self, key: str, value: Any) -> None:
        val_str = json.dumps(value) if not isinstance(value, str) else value
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO app_settings (key, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP;
                """,
                (key, val_str),
            )

    def get_all(self) -> Dict[str, Any]:
        cursor = self._conn.cursor()
        cursor.execute("SELECT key, value FROM app_settings")
        results = {}
        for row in cursor.fetchall():
            try:
                results[row[0]] = json.loads(row[1])
            except Exception:
                results[row[0]] = row[1]
        return results


class CandidateRepository:
    """Repository for managing proposed and staged style candidates."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def list_candidates(self, status: Optional[str] = "staged") -> List[Dict[str, Any]]:
        cursor = self._conn.cursor()
        if status:
            cursor.execute(
                """
                SELECT id, name, category, media_type, family, description,
                       base_generator_id, parameters_json, dsl_formula,
                       novelty_score, status, provenance, thumbnail_path, created_at
                FROM style_candidates
                WHERE status = ?
                ORDER BY created_at DESC;
                """,
                (status,),
            )
        else:
            cursor.execute(
                """
                SELECT id, name, category, media_type, family, description,
                       base_generator_id, parameters_json, dsl_formula,
                       novelty_score, status, provenance, thumbnail_path, created_at
                FROM style_candidates
                ORDER BY created_at DESC;
                """
            )
        columns = [
            "id", "name", "category", "media_type", "family", "description",
            "base_generator_id", "parameters_json", "dsl_formula",
            "novelty_score", "status", "provenance", "thumbnail_path", "created_at"
        ]
        results = []
        for row in cursor.fetchall():
            d = dict(zip(columns, row))
            try:
                d["parameters"] = json.loads(d["parameters_json"])
            except Exception:
                d["parameters"] = {}
            results.append(d)
        return results

    def save_candidate(
        self,
        candidate_id: str,
        name: str,
        category: str,
        media_type: str,
        family: str,
        description: str,
        base_generator_id: str,
        parameters: Dict[str, Any],
        dsl_formula: str,
        novelty_score: float,
        provenance: str = "procedural_discovery",
        thumbnail_path: Optional[str] = None,
        status: str = "staged",
    ) -> None:
        params_json = json.dumps(parameters)
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO style_candidates (
                    id, name, category, media_type, family, description,
                    base_generator_id, parameters_json, dsl_formula,
                    novelty_score, status, provenance, thumbnail_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    parameters_json=excluded.parameters_json,
                    dsl_formula=excluded.dsl_formula,
                    novelty_score=excluded.novelty_score,
                    status=excluded.status,
                    thumbnail_path=excluded.thumbnail_path;
                """,
                (
                    candidate_id,
                    name,
                    category,
                    media_type,
                    family,
                    description,
                    base_generator_id,
                    params_json,
                    dsl_formula,
                    novelty_score,
                    status,
                    provenance,
                    thumbnail_path,
                ),
            )

    def approve_candidate(self, candidate_id: str) -> bool:
        """Publishes candidate to the main styles table and marks it published."""
        cursor = self._conn.cursor()
        cursor.execute(
            """
            SELECT id, name, category, media_type, family, description,
                   parameters_json, thumbnail_path
            FROM style_candidates
            WHERE id = ?;
            """,
            (candidate_id,),
        )
        row = cursor.fetchone()
        if not row:
            return False

        (c_id, name, cat, m_type, fam, desc, params_json, thumb) = row

        with self._conn:
            # 1. Insert into styles
            self._conn.execute(
                """
                INSERT INTO styles (
                    id, name, category, media_type, family, description,
                    is_favorite, is_builtin, version, parameters_json, thumbnail_path
                ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, '1.0.0', ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    parameters_json=excluded.parameters_json,
                    thumbnail_path=excluded.thumbnail_path;
                """,
                (c_id, name, cat, m_type, fam, desc, params_json, thumb),
            )
            # 2. Update candidate status
            self._conn.execute(
                """
                UPDATE style_candidates
                SET status = 'published', evaluated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (candidate_id,),
            )
        return True

    def reject_candidate(self, candidate_id: str) -> bool:
        """Marks a candidate as rejected."""
        with self._conn:
            self._conn.execute(
                """
                UPDATE style_candidates
                SET status = 'rejected', evaluated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (candidate_id,),
            )
        return True

    def get_counts(self) -> Dict[str, int]:
        cursor = self._conn.cursor()
        cursor.execute("SELECT status, COUNT(*) FROM style_candidates GROUP BY status;")
        counts = {"staged": 0, "published": 0, "rejected": 0}
        for status, count in cursor.fetchall():
            if status in counts:
                counts[status] = count
        return counts

