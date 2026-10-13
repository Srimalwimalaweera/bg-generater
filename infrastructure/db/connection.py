"""SQLite database connection and lifecycle management for Background Studio.

Configures Write-Ahead Logging (WAL) and performance pragmas for concurrent,
non-blocking reads and writes on low-end hardware.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Optional

DEFAULT_DB_DIR = Path.home() / ".background_studio"
DEFAULT_DB_PATH = DEFAULT_DB_DIR / "background_studio.db"


class DatabaseManager:
    """Manages SQLite connections and schema initialization."""

    def __init__(self, db_path: Optional[Path | str] = None):
        if db_path is None:
            db_path = DEFAULT_DB_PATH
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_pragmas()

    def get_connection(self) -> sqlite3.Connection:
        """Returns a configured SQLite connection with row factories."""
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        # Enforce WAL mode and foreign keys on each new connection
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    def _initialize_pragmas(self) -> None:
        """Sets initial WAL mode."""
        with self.get_connection() as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
