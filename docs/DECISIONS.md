# Architectural Decision Records (ADR) — Background Studio

This document records the architectural and engineering decisions for **Background Studio**.
Status is clearly categorized into:
- **[APPROVED]**: Mandated by `MASTER_SPEC.md` or officially confirmed by the user.
- **[PROPOSED]**: Proposed for Phase 0 architectural review and awaiting user confirmation.

---

## Decision Summary Matrix

| ID | Decision Topic | Status | Summary |
|---|---|---|---|
| ADR-001 | Desktop GUI Framework | **[VERIFIED - Phase 1]** | PySide6 (Qt for Python) with custom QSS styling and responsive multi-view shell |
| ADR-002 | CPU-First Procedural Rendering Engine | **[VERIFIED - Phase 2]** | 12 Genuine procedural generator plugins with bounded memory scanline chunking (< 200MB) |
| ADR-003 | Streaming Video Frame Pipe to FFmpeg | **[VERIFIED - Phase 3]** | Generator yields frames piped directly to `ffmpeg.exe` stdin; zero in-memory full 4K buffering |
| ADR-004 | Autoplay Motion Thumbnail Viewport Manager | **[VERIFIED - Phase 3]** | Dynamic motion previews; strict generator integration; max concurrent loop plays |
| ADR-005 | SQLite Database & Persistence Strategy | **[VERIFIED - Phase 2]** | SQLite WAL mode, relational schema (`media_items`, `generation_jobs`), atomic transactions |
| ADR-006 | Perceptual Duplicate & QA Verification Pipeline | **[VERIFIED - Phase 2]** | ImageHash (pHash, dHash, colorhash), Laplacian banding detection, luminance clipping QA |
| ADR-007 | Declarative Style Schema & Safe Expression DSL | **[VERIFIED - Phase 4]** | Pydantic JSON schema; AST-allowlisted safe math evaluator (zero eval/exec); offline discovery engine |
| ADR-008 | Optional Gemini Integration & Isolation Boundary | **[APPROVED]** | Structured JSON generation for creative concepts; 100% offline fallback; user opt-in only |
| ADR-009 | Stock Platform Export Profiles & Policy Disclaimers | **[VERIFIED - Phase 1 & 2]** | Configurable platform profiles (Adobe Stock, Shutterstock); explicit disclaimers of no approval guarantee |
| ADR-010 | Multi-Threaded Job Scheduling & Resource Caps | **[VERIFIED - Phase 2]** | QRunnable `BatchRenderWorker` with cooperative cancellation tokens and progress signals |
| ADR-011 | Hybrid CPU/GPU Architecture & Device Detection | **[VERIFIED - Phase 1 & 2]** | Startup hardware probing, modular `RenderingBackend`, default AUTO mode, automatic graceful CPU fallback |
| ADR-012 | Independent Hardware Video Encoding Detection | **[VERIFIED - Phase 1]** | Probe FFmpeg encoders (NVENC, QSV, AMF, CPU) separately from rendering acceleration |

---

## Detailed Architectural Decision Records

### ADR-001: Desktop GUI Framework
- **Status**: **[APPROVED]** (Approved by User for Phase 1)
- **Context**: The app needs a professional dark/light UI with smooth cards, responsive layout, fluid gallery navigation, autoplaying motion cards, and low CPU/RAM overhead on Windows 10/11 (i3 6th Gen, 8GB RAM).
- **Options Considered**:
  1. *PySide6 (Qt 6 for Python)*: High performance, rich widget and graphics hierarchy, native OS file dialogs, efficient memory footprint, rock-solid threading via Qt Signals/Slots.
  2. *CustomTkinter*: Already installed in environment, but lacks advanced virtualized card galleries, smooth viewport scrolling, and robust media playback control.
  3. *Electron / Webview*: High memory footprint (Chromium engine takes 300MB+ alone), unsuitable for low-end 8GB PC baseline.
- **Decision**: Propose **PySide6** (Qt 6.8+). We will style it with a custom QSS design system adhering to the spec (#080F21 background, #111E35 cards, electric blue #3678FF, violet #7057FF, cyan #38D9FF).
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > අපි UI එක හදන්න **PySide6 (Qt)** තෝරාගැනීමට යෝජනා කරනවා. අඩු පහසුකම් ඇති පරිගණකයක (Core i3, 8GB RAM) Electron හෝ Webview වැනි ක්‍රම භාවිතා කළහොත් විශාල RAM ප්‍රමාණයක් වැය වෙනවා. PySide6 මඟින් native desktop performance, සුමට gallery scrolling, අඩු memory භාවිතය සහ ආරක්ෂිත multithreading ලබාගත හැකියි.

---

### ADR-002: CPU-First Procedural Rendering Engine
- **Status**: **[APPROVED]** (Mandated by MASTER_SPEC §14, §32)
- **Context**: Must run on low-end machines without dedicated GPU. Needs genuine mathematical generators rather than superficial color filters.
- **Decision**: Implement generators as pure mathematical functions $f(x, y, t, \text{seed})$ using vectorized NumPy operations, Pillow rasterization, and OpenCV spatial filtering. Render in chunks/tiles where spatial resolution is high (e.g., 4K).
- **Key Modules**:
  - Gradient Engine (Mesh, Multi-stop, Conic, Aurora, Polar)
  - Organic & Noise Engine (Perlin/Simplex, Fractal Brownian Motion, Curl noise, reaction-diffusion heuristics)
  - Geometric & Pattern Engine (Tessellation, Voronoi, Sacred geometry, minimal copy-space layouts)
  - Abstract & Fluid Engine (Domain warping, displacement maps, pseudo-fluid flow fields)
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > ග්‍රැෆික් කාඩ් (GPU) එකක් නැති සාමාන්‍ය පරිගණකයක වුවද ධාවනය විය හැකි පරිදි, සියලුම background images සහ video frames ගණිතමය සූත්‍ර (mathematical functions) සහ **NumPy/Pillow** මඟින් CPU එක මත සෘජුවම generate කරනු ලැබේ.

---

### ADR-003: Video Streaming to FFmpeg (Zero RAM Bloat)
- **Status**: **[APPROVED]** (Mandated by MASTER_SPEC §14, §36)
- **Context**: A 5-second 4K video at 60 FPS contains 300 uncompressed frames ($3840 \times 2160 \times 3 \text{ bytes} \approx 7.46 \text{ GB}$ of raw data). Storing this in RAM would crash an 8GB PC.
- **Decision**: Video rendering MUST use streaming frame generation. The generator function yields one frame at a time, writes the raw RGB bytes directly to the `stdin` pipe of a child `ffmpeg.exe` process, and immediately frees the frame memory.
- **Audio/Metadata**: Videos generated will be pristine video-only MP4 (H.264 / yuv420p) with seamless looping flags where applicable.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > 4K Video එකක සියලුම frames එකවර RAM එකට නොගෙන, එක් frame එකක් සාදා සෘජුවම **FFmpeg subprocess** එකට stream කර encode කරනු ලැබේ. මේ නිසා 8GB RAM ඇති පරිගණකයක පවා RAM එක crash නොවී 4K video පහසුවෙන් render කළ හැක.

---

### ADR-004: Autoplay Motion Thumbnail Viewport Manager
- **Status**: **[APPROVED]** (Approved by User for Phase 1)
- **Context**: Video Motion Styles gallery needs autoplaying thumbnails, but playing 50 videos concurrently will peg CPU usage to 100%.
- **Decision**:
  1. Motion thumbnails will be pre-rendered or cached as ultra-lightweight animated WebP files (or low-bitrate 240p H.264 clips) of 3-5 seconds duration.
  2. Implement a `ViewportVisibilityTracker`: Only cards currently visible in the active scroll area are eligible to play.
  3. Strict Concurrency Limiter: Maximum **2 to 3 cards** play motion concurrently. When scrolled out of view, playback immediately pauses and releases resources.
  4. Hover/Click focus: Hovering on any motion card gives it immediate playback priority.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > Style gallery එකේ video thumbnails ස්වයංක්‍රීයව play වන විට CPU එක overload නොවීමට, screen එකේ පෙනෙන cards පමණක් හඳුනාගෙන (Visibility Observer), එකවර උපරිම thumbnails 2-3 ක් පමණක් play වන සේ සීමා කරනු ලැබේ. Screen එකෙන් ඉවතට scroll වන විට playback pause වේ.

---

### ADR-005: SQLite Database & Persistence Strategy
- **Status**: **[APPROVED]** (Mandated by MASTER_SPEC §12, §50)
- **Context**: Need fast, reliable, crash-resilient storage for generation history, seeds, parameters, perceptual hashes, QA reports, and favorite styles.
- **Decision**: Use embedded SQLite (`background_studio.db`) with:
  - WAL mode (`PRAGMA journal_mode=WAL;`) for high-concurrency non-blocking reads/writes.
  - Foreign key constraints enabled.
  - Tables: `styles`, `jobs`, `media_items`, `quality_reports`, `style_candidates`, `export_profiles`, `app_settings`.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > පද්ධතියේ සියලුම දත්ත, styles, seeds, batch history සහ quality reports ගබඩා කිරීමට crash-proof **SQLite (WAL mode)** භාවිතා කරනු ලැබේ.

---

### ADR-006: Duplicate & QA Verification Pipeline
- **Status**: **[APPROVED]** (Mandated by MASTER_SPEC §12, §49, §50)
- **Context**: Generated batches must not produce near-identical copies or visually broken media (banding, clipping, harsh seams, looping jumps).
- **Decision**: Multi-stage automated QA gate before saving/registering media:
  1. *Perceptual Hash*: Compute 64-bit `pHash`, `dHash`, and `colorhash` using `imagehash`. Reject or flag candidates with Hamming distance $\le 4$ against current batch and historical records.
  2. *Color Banding Detector*: Gradient smoothness analysis on 2nd-derivative laplacian variance in color channels.
  3. *Luminance Clipping*: Detect clipped highlights ($> 252$) or crushed shadows ($< 3$) exceeding safety thresholds.
  4. *Seamless Loop Boundary QA*: Compare frame $0$ and frame $N-1$ using Mean Squared Error (MSE) and SSIM to guarantee flawless video looping.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > එකම ආකාරයේ backgrounds නැවත නැවත හැදීම වැළැක්වීමට **Perceptual Hash (pHash)** භාවිතා කරන අතර, video එකේ මුල් frame එක සහ අවසන් frame එක අතර වෙනස මැන බලා (SSIM loop check) කිසිදු ගැස්මක් නොමැතිව seamless loop වන බව තහවුරු කරයි.

---

### ADR-007: Declarative Style Schema & Safe Expression DSL
- **Status**: **[APPROVED]** (Mandated by MASTER_SPEC §39, §45)
- **Context**: Styles must be versioned, extensible JSON files. AI or procedural discovery must not execute insecure Python code.
- **Decision**:
  - Pydantic models define schema (`style_schema.json` v1.0.0).
  - Mathematical animation and color evolution formulas use a constrained AST-parsed Expression DSL.
  - Permitted operators: `+`, `-`, `*`, `/`, `%`, `**`, `sin`, `cos`, `tan`, `atan2`, `noise2d`, `noise3d`, `fbm`, `clamp`, `lerp`, `step`, `smoothstep`.
  - Strictly prohibit function definitions, imports, attribute access, or system calls.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > Style එකක් යනු ආරක්ෂිත JSON ලේඛනයකි. පරිගණකයේ ආරක්ෂාවට හානි විය හැකි අනාරක්ෂිත Python code (`eval` හෝ `exec`) කිසිවිටෙකත් execute නොකරන අතර, ගණිතමය සූත්‍ර පමණක් safe math parser (DSL) එකක් හරහා ක්‍රියාත්මක කෙරේ.

---

### ADR-008: Optional Gemini Integration & Isolation Boundary
- **Status**: **[VERIFIED - Phase 5]** (Mandated by MASTER_SPEC §44, §45)
- **Context**: User may optionally connect a Gemini API key to brainstorm new motion concepts and declarative style parameters.
- **Decision**:
  - The app MUST be 100% functional without an API key or internet access (validated in `test_gemini_offline_mode_without_api_key`).
  - Standard library `urllib.request` REST client ensures zero added third-party dependencies and 100% offline fallback when key is absent.
  - API calls only occur when the user explicitly clicks a discovery/generation action.
  - Prompt returns strict JSON adhering to the Pydantic Style Schema (`response_mime_type="application/json"`).
  - LLM outputs are checked through AST `SafeDSLEvaluator` to sanitize and reject any untrusted math expression.
  - Schema-validated output is placed into the "Staged/Proposed" queue with `provenance="gemini_proposal"` for user inspection and manual approval.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > Gemini AI භාවිතය සම්පූර්ණයෙන්ම optional වේ. API key එකක් නැතිවද app එක 100% offline ක්‍රියා කරයි. Gemini භාවිතා කරන විටද එයින් ලැබෙන්නේ design parameters අඩංගු JSON දත්ත පමණක් වන අතර safe AST DSL parser එක හරහා සූත්‍ර පරීක්ෂා කර පරිශීලකයාගේ අනුමැතිය (human approval) සහිතව staged queue එකට ඇතුළත් කෙරේ. කිසිදු style එකක් ස්වයංක්‍රීයව publish නොවේ.

---

### ADR-009: Stock Platform Export Profiles & Policy Disclaimers
- **Status**: **[VERIFIED - Phase 6]** (Mandated by MASTER_SPEC §5, §25, §53)
- **Context**: Contributors export to Adobe Stock and Shutterstock with specific requirements (resolutions, file formats, metadata CSV/JSON, keyword bounds).
- **Decision**:
  - Provide configurable presets for Adobe Stock, Shutterstock, and Generic Studio ([`core/export/profiles.py`](file:///c:/Users/DSW/Desktop/BG/BackgroundStudio/core/export/profiles.py)).
  - Validate resolutions (min 4.0 MP), formats (JPEG sRGB / PNG / MP4), video duration (5–60s), and keyword limits via [`ProfileValidator`](file:///c:/Users/DSW/Desktop/BG/BackgroundStudio/core/export/validator.py).
  - Automatically format and generate platform-specific contributor CSVs (`adobe_stock_metadata.csv`, `shutterstock_metadata.csv`, `catalog_metadata.csv`) and atomic sidecar JSON files via [`StockMetadataExporter`](file:///c:/Users/DSW/Desktop/BG/BackgroundStudio/core/export/metadata_generator.py).
  - Explicit UI Banner: Golden caution notice in [`ExportProfilesView`](file:///c:/Users/DSW/Desktop/BG/BackgroundStudio/app/ui/views/simple_views.py) stating presets assist technical compliance, but stock platform acceptance, novelty, and financial earnings are never guaranteed.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > Adobe Stock සහ Shutterstock සඳහා අවශ්‍ය technical specifications (min 4MP, JPEG sRGB, MP4 loop 5-60s, keywords CSV, atomic sidecar JSON) ස්වයංක්‍රීයව සකස් කර දෙන pre-flight validator එකක් නිර්මාණය කර ඇත. Stock site එක මඟින් assets අනුමත කිරීම හෝ මුදල් ඉපයීම පිළිබඳව කිසිදු ව්‍යාජ පොරොන්දුවක් ලබා නොදෙන බවට explicit disclaimer එකක් app එකෙහි ඇතුළත් කර ඇත.

---

### ADR-010: Multi-Threaded Job Scheduling & Resource Caps
- **Status**: **[APPROVED]** (Approved by User for Phase 1)
- **Context**: Background generation must not freeze the UI or consume 100% of the CPU, leaving the computer unresponsive.
- **Decision**:
  - Job Queue engine runs on background threads decoupled from the UI thread via Qt Signals.
  - Default CPU thread allocation: `max(1, os.cpu_count() - 1)` (configurable in Settings).
  - Cooperative cancellation: Every generator checks a `cancellation_token` between frame iterations.
  - Pause/Resume: Safely pause job queue between items or frames.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > පරිගණකය හිරවීම (freeze වීම) වැළැක්වීමට background generation ක්‍රියාවලිය වෙනම background threads වල ධාවනය වන අතර, එක core එකක් OS එකට සහ UI එකට ඉතිරි කර තබයි. ඕනෑම මොහොතක render එක Pause හෝ Cancel කළ හැක.

---

### ADR-011: Hybrid CPU/GPU Architecture & Device Detection
- **Status**: **[APPROVED]** (User Mandated Requirement)
- **Context**: Users may have dedicated or integrated GPUs (NVIDIA, AMD, Intel) on Windows 10/11 x64. The application must support automatic hardware-aware rendering without breaking CPU-only compatibility for lower-end machines.
- **Decision**:
  - Detect available GPUs, driver versions, VRAM, and supported compute APIs (DirectX/DXGI, Vulkan, OpenGL, OpenCL, and CUDA where present) at startup.
  - Provide a modular `RenderingBackend` abstraction decoupling scene generation from hardware execution.
  - Default to `AUTO` mode: Prefer a validated GPU backend if present and stable; otherwise run the optimized CPU backend.
  - Automatic CPU Fallback: If GPU device context initialization, compilation, or rendering fails (e.g. driver crash, out-of-memory, device loss), seamlessly fall back to CPU, preserve generated files, and notify the user.
  - Never claim GPU acceleration when actually executing on CPU.
  - Phase 1 delivers hardware detection foundation, backend contracts, UI settings, and CPU fallback architecture.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > App එක start වන විටම පරිගණකයේ ඇති GPUs (NVIDIA, AMD, Intel) සහ drivers ස්වයංක්‍රීයව හඳුනාගනී. Default mode එක **AUTO** වන අතර, සුදුසු GPU එකක් ඇත්නම් එය භාවිතා කරයි. GPU එකක් නැතිනම් හෝ GPU එකේ error එකක්/VRAM මදිවීමක් ඇති වුවහොත් කිසිදු crash වීමකින් තොරව ස්වයංක්‍රීයව **CPU Backend** එකට මාරු වේ (Automatic Fallback).

---

### ADR-012: Independent Hardware Video Encoding Detection
- **Status**: **[APPROVED]** (User Mandated Requirement)
- **Context**: GPU rendering (synthesizing frames) and hardware video encoding (compressing frames to H.264/MP4 via NVENC/QSV/AMF) are separate hardware pipelines.
- **Decision**:
  - Separately probe FFmpeg (`C:\ffmpeg\bin\ffmpeg.exe`) for encoder codecs: `h264_nvenc` (NVIDIA), `h264_qsv` (Intel QuickSync), `h264_amf` (AMD AMF), and fallback software `libx264`.
  - Provide a dedicated UI setting for Hardware Video Encoding Preference (Auto / NVENC / QSV / AMF / Software libx264).
  - Test encoder availability independently from the 3D/compute rendering backend.
- **Sinhala Explanation (සිංහල පැහැදිලි කිරීම)**:
  > Background frames render කිරීම සහ ඒවා video එකක් ලෙස encode කිරීම වෙනම ක්‍රියාවලි දෙකකි. FFmpeg හි ඇති Hardware Encoders (NVENC, Intel QuickSync, AMD AMF) වෙනම පරීක්ෂා කර UI Settings හි තෝරාගැනීමට ඉඩ සලසයි.
