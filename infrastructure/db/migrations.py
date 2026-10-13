"""SQLite database migrations and schema setup for Background Studio."""

from __future__ import annotations

import sqlite3
from typing import List


INITIAL_SCHEMA_SQL = """
-- Schema migration v1.0.0

CREATE TABLE IF NOT EXISTS styles (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Abstract',
    media_type TEXT NOT NULL, -- 'image', 'video', 'both'
    family TEXT NOT NULL,     -- 'gradients', 'waves', 'organic', 'geometric', 'noise', 'tunnel'
    description TEXT,
    is_favorite INTEGER NOT NULL DEFAULT 0,
    is_builtin INTEGER NOT NULL DEFAULT 1,
    version TEXT NOT NULL DEFAULT '1.0.0',
    parameters_json TEXT NOT NULL DEFAULT '{}',
    thumbnail_path TEXT,
    motion_preview_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS media_items (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    media_type TEXT NOT NULL, -- 'image' or 'video'
    style_id TEXT REFERENCES styles(id) ON DELETE SET NULL,
    seed INTEGER NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    fps INTEGER DEFAULT 0,
    duration REAL DEFAULT 0.0,
    filepath TEXT NOT NULL UNIQUE,
    thumbnail_path TEXT,
    phash TEXT,
    dhash TEXT,
    colorhash TEXT,
    file_size_bytes INTEGER DEFAULT 0,
    render_backend TEXT DEFAULT 'CPU',
    qa_status TEXT DEFAULT 'passed',
    provenance TEXT DEFAULT 'procedural',
    is_favorite INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS generation_jobs (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'running', 'completed', 'paused', 'cancelled', 'failed'
    media_type TEXT NOT NULL DEFAULT 'image',
    target_quantity INTEGER NOT NULL DEFAULT 1,
    completed_count INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,
    parameters_json TEXT DEFAULT '{}',
    output_dir TEXT NOT NULL,
    render_backend TEXT DEFAULT 'CPU',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quality_reports (
    id TEXT PRIMARY KEY,
    media_item_id TEXT REFERENCES media_items(id) ON DELETE CASCADE,
    phash_distance_min INTEGER,
    banding_score REAL,
    clipping_ratio REAL,
    loop_ssim REAL,
    loop_mse REAL,
    qa_verdict TEXT NOT NULL DEFAULT 'passed', -- 'passed', 'flagged', 'rejected'
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hardware_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cpu_name TEXT NOT NULL,
    gpu_name TEXT,
    vram_mb INTEGER DEFAULT 0,
    render_mode TEXT DEFAULT 'auto',
    hardware_encoders TEXT,
    last_probed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS style_candidates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Abstract',
    media_type TEXT NOT NULL DEFAULT 'both',
    family TEXT NOT NULL,
    description TEXT,
    base_generator_id TEXT NOT NULL DEFAULT 'wave_ribbons',
    parameters_json TEXT NOT NULL DEFAULT '{}',
    dsl_formula TEXT NOT NULL DEFAULT '',
    novelty_score REAL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'staged', -- 'staged', 'published', 'rejected'
    provenance TEXT NOT NULL DEFAULT 'procedural_discovery', -- 'procedural_discovery', 'crossover', 'mutation', 'gemini_proposal'
    thumbnail_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    evaluated_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_candidates_status ON style_candidates(status);
CREATE INDEX IF NOT EXISTS idx_styles_media_type ON styles(media_type);
CREATE INDEX IF NOT EXISTS idx_styles_category ON styles(category);
CREATE INDEX IF NOT EXISTS idx_media_style_id ON media_items(style_id);
CREATE INDEX IF NOT EXISTS idx_media_seed ON media_items(seed);
CREATE INDEX IF NOT EXISTS idx_media_created ON media_items(created_at);
"""


def apply_migrations(conn: sqlite3.Connection) -> None:
    """Applies all initial schema migrations."""
    with conn:
        conn.executescript(INITIAL_SCHEMA_SQL)
