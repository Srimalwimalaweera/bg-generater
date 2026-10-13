# -*- mode: python ; coding: utf-8 -*-
"""Production PyInstaller spec for Background Studio Windows x64 desktop application."""

import sys
from pathlib import Path

block_cipher = None

# Collect all declarative styles data files
datas = [
    ('core/styles', 'core/styles'),
]

# Hidden imports for dynamic generator catalog and Qt components
hiddenimports = [
    'core',
    'core.acceleration',
    'core.acceleration.hardware_detector',
    'core.acceleration.cpu_backend',
    'core.acceleration.fallback_manager',
    'core.generation',
    'core.generation.generator_catalog',
    'core.generation.generators',
    'core.motion',
    'core.motion.motion_timeline',
    'core.quality',
    'core.quality.qa_pipeline',
    'core.discovery',
    'core.discovery.safe_dsl',
    'core.discovery.discovery_engine',
    'core.export',
    'core.export.profiles',
    'core.export.validator',
    'core.export.metadata_generator',
    'core.export.export_manager',
    'infrastructure.db',
    'infrastructure.db.database',
    'infrastructure.db.migrations',
    'infrastructure.db.repositories',
    'infrastructure.ffmpeg',
    'infrastructure.ffmpeg.streaming_pipe',
    'integrations.gemini',
    'integrations.gemini.client',
    'integrations.gemini.concept_generator',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'numpy',
    'PIL',
    'imagehash',
]

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest'],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='BackgroundStudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Windowed desktop application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='BackgroundStudio',
)
