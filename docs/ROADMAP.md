# Development Roadmap & Milestone Plan — Background Studio

Version: 0.1 Planning Baseline  
Target Baseline: Windows 10/11 64-bit, Intel Core i3 (6th Gen), 8GB RAM, SSD, CPU-Only (No GPU required).

---

## High-Level Phase Overview

| Phase | Title | Focus & Core Deliverables | Target Status |
|---|---|---|---|
| **Phase 0** | **Architecture & Governance** | Spec analysis, environment audit, ADRs, roadmap, testing plan, user approval | **COMPLETED & APPROVED** |
| **Phase 1** | **Foundation, UI Shell & Hardware Abstraction** | PySide6 UI, Dark/Light theme, SQLite DB, Style Schema, Live tab counts, genuine preview generators, Hybrid CPU/GPU detection & backend contracts | **ACTIVE (In Progress)** |
| **Phase 2** | **Image Generation Engine (CPU & Hybrid)** | Procedural math image generators, deterministic seeds, batch worker, image QA, hardware-aware execution | Pending Phase 1 Approval |
| **Phase 3** | **Motion Engine & Video Streaming** | $f(x,y,t,\text{seed})$ engine, streaming FFmpeg pipe (NVENC/QSV/AMF/CPU), loop QA, autoplay motion cards | Pending Phase 2 |
| **Phase 4** | **Style Discovery & Safe DSL** | Procedural mutation, crossover, novelty heuristics, AST math DSL, staging review | Pending Phase 3 |
| **Phase 5** | **Optional Gemini Assistant** | Sandboxed JSON style/motion generator, prompt templates, 100% offline isolation | Pending Phase 4 |
| **Phase 6** | **Export Profiles, History & Distribution** | Adobe/Shutterstock presets, CSV metadata, QA reporting, Windows packaging | Pending Phase 5 |

---

## Detailed Milestone Specifications

### Phase 0: Architecture, System Audit & Governance
- **Status**: Completed & Approved by User (2026-10-13)
- **Objectives Delivered**:
  1. Complete system audit (Python 3.13, FFmpeg at `C:\ffmpeg\bin\ffmpeg.exe`, dependencies).
  2. Defined modular clean architecture.
  3. Authored `AGENTS.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/PROGRESS.md`, and `docs/TESTING.md`.
  4. Formulated UI Design System tokens (Dark `#080F21` and Light themes).
  5. User reviewed and formally approved P01–P08 and authorized Phase 1.

---

### Phase 1: Foundation, UI Shell, Database, Style Registry & Hardware Abstraction (Current Phase)
- **Objectives**:
  1. Virtual Environment & Scaffolding: Setup project-local `.venv`, initialize git repo, install free dependencies (`PySide6`, `pydantic`, `pytest`).
  2. Hybrid CPU/GPU Acceleration Foundation:
     - Hardware detection subsystem: Probes Windows GPUs, drivers, graphics/compute APIs (DirectX, Vulkan, OpenGL, OpenCL, CUDA), VRAM, and FFmpeg video encoders (NVENC, QSV, AMF, CPU).
     - Modular `RenderingBackend` abstraction with default `AUTO` mode.
     - Automatic graceful CPU fallback architecture.
  3. Database Layer (`infrastructure/db`): SQLite with WAL mode, migrations, and repositories for styles, settings, and jobs.
  4. Declarative Style Model (`core/styles`): Pydantic schema v1.0.0 and style catalog registry with authentic procedural styles.
  5. Genuine Preview Generators: Real procedural image and periodic motion preview generators (no fake stock images or fabricated counts).
  6. Modern Desktop UI Shell:
     - Navigation Sidebar with 10 destinations.
     - Style Collections screen with 3 top tabs (**All Styles**, **Video Motion Styles**, **Image Styles**) with **live independent counts** from database.
     - Working search, filter, favorites, and preview details.
     - Motion Thumbnail Cards with visibility observer and concurrency limiter ($\le 2$ playing).
     - Performance Settings: Auto/Prefer GPU/CPU Only, detected hardware info, fallback toggle, encoder preference, CPU thread/RAM limits.
     - Full Dark Mode (#080F21 default) and polished Light Mode.
  7. Automated Tests & Early Packaging Smoke Test:
     - Unit tests for database, schema, hardware detection, CPU backend fallback, and generator determinism.
     - PyInstaller packaging smoke test.
- **Sinhala Overview (සිංහල සාරාංශය)**:
  > **Phase 1** හිදී UI රාමුව, SQLite database, සැබෑ procedural preview generators, Style Collections පිටුවේ Image සහ Video live counts, සහ පරිගණකයේ ඇති GPUs ස්වයංක්‍රීයව හඳුනාගන්නා **Hybrid Hardware Detection & Backend Fallback** පද්ධතිය නිර්මාණය කරනු ලැබේ.
- **Exit Criteria**:
  - Runnable PySide6 desktop app with responsive dark/light UI and working live count tabs.
  - Hardware detection accurately identifies GPU, driver, APIs, and FFmpeg encoders.
  - Automated test suite passes 100%.
  - Verified no UI thread blocking during generation.

---

### Phase 2: CPU Image Generation Engines & QA Pipeline
- **Objectives**:
  1. Implement Procedural Generator Base Class and Plugin Architecture (`core/generation/`).
  2. Build Procedural Design Families:
     - Mesh & Multi-stop Gradients, Aurora, Conic, and Polar fields.
     - Organic Blob Compositions and Abstract Curves/Waves.
     - Geometric Tiling, Voronoi, Minimal copy-space layouts.
     - Noise & Fractal Textures (FBM, Simplex, Domain Warping).
     - Abstract 3D-inspired shading and pseudo-glass/metallic effects.
  3. Seed & Reproducibility System:
     - 64-bit integer deterministic seed RNG.
     - Re-render verification: exact identical seed produces matching pixel output.
  4. QA & Duplicate Detection Pipeline (`core/quality/`):
     - Perceptual hash calculation (`pHash`, `dHash`, `colorhash`).
     - Gradient color-banding detection via Laplacian variance.
     - Luminance clipping / over-exposure checks.
  5. Asynchronous Batch Worker with progress callbacks, cancellation tokens, and non-blocking UI.
- **Sinhala Overview (සිංහල සාරාංශය)**:
  > **Phase 2** මඟින් CPU එක මත ක්‍රියාත්මක වන ප්‍රධාන background image generators (gradients, waves, geometric, organic textures) නිපදවන අතර, එකම seed එකෙන් නැවතත් එම image එකම ලබාගත හැකි බවට සහ duplicates වැළැක්වීමට (pHash QA) සහතික කරයි.
- **Exit Criteria**:
  - User can click "Start" with only quantity specified and receive generated image batch.
  - 10 distinct procedural style plugins fully verified.
  - Batch generation is cancellable with zero UI thread freezing.

---

### Phase 3: Motion Engine, Video Streaming & Autoplay Thumbnails
- **Objectives**:
  1. Implement Time-Dependent Motion Core (`core/motion/`):
     - Functions $f(x, y, t, \text{seed})$ with easing, velocity, curl flow, and procedural particle systems.
     - Time loop parameter $t \in [0, 1)$ with periodic wrapping.
  2. Streaming FFmpeg Video Pipe (`infrastructure/ffmpeg/`):
     - Frame-by-frame streaming directly to `ffmpeg.exe` stdin pipe.
     - Zero uncompressed 4K frame accumulation in RAM (< 500 MB RAM ceiling during video render).
     - Standard MP4 (H.264 / yuv420p, 1080p and 4K presets).
  3. Seamless Looping Validation (`core/quality/loop_qa.py`):
     - Automated SSIM and MSE comparison between start and end frames to ensure jump-free loops.
  4. Autoplay Motion Thumbnail Viewport Manager:
     - Generate cached 240p animated WebP / lightweight MP4 loop previews for video styles.
     - Implement `ViewportVisibilityTracker`: only visible cards play.
     - Concurrency limiter: max 2-3 motion cards play simultaneously; pause immediately when scrolled offscreen.
- **Sinhala Overview (සිංහල සාරාංශය)**:
  > **Phase 3** හිදී animated video engine එක හදනු ලැබේ. 4K වීඩියෝවක් render වන විට පරිගණකයේ RAM එක පිරී නොයන ලෙස FFmpeg එකට frames stream කරන අතර, style gallery එකේ video thumbnails බාධාවකින් තොරව (max 2-3 concurrently) autoplay වීමට සලස්වයි.
- **Exit Criteria**:
  - Seamlessly looping MP4 video rendered without frame drops.
  - Peak RAM remains strictly below 750 MB during continuous 1080p/4K video generation.
  - Video style gallery smoothly autoplays visible cards with strict concurrency limit.

---

### Phase 4: Procedural Style Discovery & Safe Math DSL
- **Objectives**:
  1. Declarative Grammar-Based Scene Synthesis (`core/discovery/`):
     - Compatible primitive combination (e.g., Aurora palette + wave warp + organic blobs).
     - Mutation and crossover operators on existing style parameters.
  2. Safe Mathematical Expression DSL:
     - Abstract Syntax Tree (AST) evaluator with strictly allowlisted operators (`sin`, `cos`, `noise`, `lerp`).
     - Absolute zero execution of un-sandboxed Python code.
  3. Novelty Scoring & Quality Heuristics:
     - Compare candidate styles against existing catalog using parameter vector distance and perceptual sample hashes.
     - Reject near-duplicates automatically.
  4. Discovery Staging Workflow:
     - Staged/Proposed styles queue in UI.
     - User inspects sample renders, approves to "Published" collection, or rejects with feedback.
     - Version history and safe rollback support.
- **Sinhala Overview (සිංහල සාරාංශය)**:
  > **Phase 4** හිදී නව styles ස්වයංක්‍රීයව සොයාගන්නා (Style Discovery) පද්ධතිය හදයි. මෙහිදී ආරක්ෂිත math formula evaluator (DSL) එකක් පමණක් ක්‍රියාත්මක වන අතර, සොයාගන්නා නව styles මුලින්ම Staged queue එකට පැමිණ පරිශීලකයාගේ අනුමැතියෙන් පසු main library එකට එක්වේ.
- **Exit Criteria**:
  - Discovery engine generates valid, novel candidate JSON styles locally without external network.
  - Safe DSL evaluator strictly blocks unauthorized tokens or functions.
  - Staging and approval flow fully operational in UI.

---

### Phase 5: Optional Gemini API Design Assistant
- **Objectives**:
  1. Gemini Client Integration (`integrations/gemini/`):
     - Integration using official `google-genai` SDK with strict offline fallback (app 100% works without API key).
     - Secure credential storage (Windows Credential Locker / environment variables, never plain text).
  2. Motion & Palette Concept Prompts:
     - Structured JSON output constrained to Pydantic Style Schema (`response_mime_type="application/json"`).
     - Translates user artistic prompts (e.g., "Deep ocean bio-luminescence") into procedural parameters and safe DSL formulas.
  3. Strict Security Sandbox & Policy Transparency:
     - AI-generated styles routed directly to Staged Discovery queue for user review.
     - Clear disclosure: mark all AI-assisted assets in metadata for platform compliance.
- **Sinhala Overview (සිංහල සාරාංශය)**:
  > **Phase 5** හිදී අවශ්‍ය නම් පමණක් Gemini AI සම්බන්ධ කර creative concepts ලබාගත හැක. මෙය 100% optional වන අතර කිසිදු අනාරක්ෂිත code එකක් ධාවනය නොවේ. සියලු AI යෝජනා JSON ලෙස ලැබී පරිශීලකයාගේ පරීක්ෂාවට යොමු කෙරේ.
- **Exit Criteria**:
  - Application runs seamlessly with API key unset.
  - When enabled, Gemini output strictly conforms to Style Schema JSON.
  - Zero arbitrary code execution vulnerability.

---

### Phase 6: Stock Export Profiles, Metadata, QA & Windows Packaging
- **Objectives**:
  1. Stock Platform Presets (`core/export/`):
     - **Adobe Stock Profile**: Min 4MP (typically 3000x2000+), JPG/PNG, MP4 (1080p/4K), CSV metadata formatting.
     - **Shutterstock Profile**: Min 4MP, sRGB, MP4 (1080p/4K), standard keyword constraints.
     - **Generic Profile**: Custom resolutions, lossless PNG/TIFF, uncompressed audio-less MP4.
     - Explicit UI Disclaimer Banner regarding platform approval rules.
  2. Metadata Generation & Injection:
     - Output metadata CSV/JSON with title, description, 20-40 keywords, seed, QA status, and provenance.
     - Atomic collision-safe file writes (no accidental overwrites).
  3. Library & Batch History Management (`app/ui/`):
     - Filter, search, inspect QA metrics, and re-render directly from seed.
  4. Packaging & Distribution:
     - PyInstaller Windows x64 build configuration with bundled FFmpeg binary path detection.
     - Performance validation on low-end test bench (Core i3, 8GB RAM).
- **Sinhala Overview (සිංහල සාරාංශය)**:
  > **Phase 6** හිදී Adobe Stock සහ Shutterstock සඳහා ගැලපෙන exports, CSV metadata generation, batch history, සහ Windows desktop installer (PyInstaller) සාදා app එක සම්පූර්ණ කරනු ලැබේ.
- **Exit Criteria**:
  - Complete standalone Windows build functioning on a clean Windows machine without Python pre-installed.
  - Metadata CSV validated against contributor guidelines.
