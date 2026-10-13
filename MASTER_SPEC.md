# BACKGROUND STUDIO — MASTER PRODUCT & ENGINEERING SPECIFICATION
Version: 0.1 planning baseline | October 2026

## Mission
Build a professional Windows desktop application that automatically produces commercially useful procedural stock background images and animated background videos. Target workflows include Adobe Stock and Shutterstock, but never promise acceptance, uniqueness, earnings, or copyright eligibility. Do not assume the platforms' rules are identical. Research current contributor policies before implementing platform-specific claims and keep those policies configurable.

## Non-negotiable product goals
- One-click batch production: user can enter only the quantity and press Start; all other settings have sensible persistent defaults.
- Separate image and video production, plus optional combined jobs. Distinguish total quantity from quantity per media type.
- Entirely local/offline core generation, no mandatory paid AI API, no watermark, no third-party stock imagery, no trademarked imagery.
- Procedural mathematical generators with many genuinely distinct design families, not superficial recolors of one template.
- Deterministic seeds, reproducible projects, variation tracking, persistent generation history, duplicate/near-duplicate avoidance.
- Native-feeling responsive modern desktop UI with dark/light theme, smooth animations, cards, tooltips, searchable galleries, progress, cancel/pause/resume, graceful errors.
- Target baseline Windows 10 64-bit, Intel Core i3 6th generation, 8GB RAM, SSD, no dedicated GPU. CPU-only operation is mandatory; GPU optional. Bounded memory and streaming renders; no full 4K video held in RAM.
- Extensible, testable modular architecture; no single giant script.

## Main navigation
1. Dashboard/Home: quick start, recent jobs, counts, disk use, system status.
2. Quick Generate: images/videos/both, quantity, aspect ratio, resolution, duration, FPS, formats, random/mixed styles or selected collection, seed controls, output location, export profile; persistent defaults; clear resource estimates.
3. Style Collections: top tabs All Styles, Video Motion Styles, Image Styles, with live independent counts in each tab header. Search, filters, sorting, favorites, recently added, category tags.
4. Image Styles: high-quality representative static thumbnails, preview, style details, supported settings, sample seeds, generate with this style.
5. Video Motion Styles: lightweight auto-playing thumbnail previews (only visible cards, limit concurrent playback, pause offscreen), hover/selection preview, loop/full preview, motion parameters, generate with this style.
6. My Library: generated media browser, preview, open file/folder, metadata, favorite, filter, re-render from seed.
7. Batch History: job queue, logs, progress, outcomes, skipped/rejected candidates, resume/retry.
8. Export Profiles: Adobe Stock, Shutterstock, Generic; format and technical presets, metadata validation, policy notices; no approval guarantee.
9. Style Discovery: proposed candidates, automated test reports, similarity, manual approval/rejection, history and rollback, automatic discovery toggle, budget/resource caps.
10. Settings: performance, CPU threads, memory cap, paths, defaults, appearance, API integration, logs, security.

## UI visual design
Reference: premium professional creative software, not a generic admin dashboard. Dark theme default: app background #080F21; sidebar #0C162B; elevated cards #111E35; subtle border #263956; primary electric blue #3678FF; secondary violet #7057FF; cyan highlight #38D9FF; main text #F3F6FF; muted text #9BAEC9; success #28C99A; warning #F4B860; danger #F46B78. Use blue-violet gradients sparingly for primary actions and selected states. Rounded cards 12–16px, generous spacing, accessible contrast, compact modern typography, icons, skeleton loaders, informative empty states, responsive layout. Also support polished light theme. No paywall, Pro upsell, fake quotas or fabricated metrics. Show real library counts only.

## Image generator families (extensible plugins)
Mesh and multi-stop gradients; radial/linear/conic gradients; aurora gradients; organic blob compositions; abstract curves/waves; geometric tiling; seamless repeating patterns; line-art backgrounds; dots/grids; minimal copy-space compositions; noise/fractal textures; procedural paper/fabric-like textures; light/bokeh abstractions; interference/moire where visually safe; fluid-like distortion; metallic/glass-inspired shaders; abstract 3D-inspired forms. Quality and uniqueness must come from compositional grammar, controlled color theory, topology, geometry, lighting, layering, and parameter families, not random RGB values alone.

## Video motion engine
Render continuous time-dependent functions f(x,y,t,seed) or scene graphs rather than hard-coded keyframes. Support position x/y/z (simulated depth or real optional 3D), velocity, acceleration, rotations, scale, deformation, easing, turbulence, curl/noise flow, procedural particles, gradients, phase offsets, palette evolution, depth/parallax, layered compositing. Styles: fluid waves, flowing gradients, aurora/light, particles/trails, geometric transforms/tunnels, animated line patterns, bokeh, subtle atmospheric effects, organic morphs. Support configurable duration, FPS, aspect ratio, seamless periodic looping, loop continuity validation, temporal anti-aliasing where feasible, consistent frame pacing, and artifact/flicker tests. Use streaming frame generation and FFmpeg encoding; ensure valid output codecs and pixel formats. Preview quality distinct from final render.

## Dynamic style discovery and updates
- Style definition is a versioned, declarative JSON document validated against a schema: style id, family, compatible renderer/plugin, parameter ranges, palette rules, animation formulas from a safe preapproved DSL, constraints, thumbnail/preview references, provenance, version, tests.
- Automatic non-AI discovery: sample parameters, combine compatible primitives, grammar-based scene synthesis, controlled mutation/crossover, novelty scoring, quality heuristics and near-duplicate rejection.
- A variation is not automatically a new style. Promote only meaningfully different validated candidates to the style collection.
- Auto-discover at user-selected cadence or on demand; disabled by default for expensive background tasks; run locally with resource limits.
- Separate staged/pending and published libraries, manual approval option, safe rollback and version history.
- Optional Gemini API assists with motion concepts, declarative style proposals, procedural formulas and code drafts. The app MUST function fully without an API key. Never send sensitive user data without consent.
- Never execute arbitrary AI-generated Python/JS code automatically. Validate proposals against schema/allowlisted operators, run untrusted code only in a real isolated sandbox with time/resource limits and no filesystem/network privileges; if isolation is unavailable, require manual developer review and never execute it.
- Optional updates from a signed, trusted style-pack catalog may be supported later; do not claim automatic internet discovery of all trends or styles.

## Quality, novelty and stock suitability
- Check output dimensions, encoding, bit depth/color space, corruption, gradients for banding, seams for seamless tiles, clipped highlights, unwanted artifacts, video flicker, motion discontinuity, loop boundaries, duplicate/near-duplicate similarity using perceptual hashes plus embedding or structural metrics if locally feasible.
- Avoid excessive similarity across batch and history. Store seed, engine version, parameters, output checksum, thumbnail and quality report in SQLite.
- Optimize composition for real design uses: copy space, legible contrast regions, balanced negative space, restrained color palettes, backgrounds useful in presentations, advertising, web and video.
- Keep rejection and retry thresholds tunable; avoid rejecting every candidate; report uncertainty. No automated system can guarantee stock approval or novelty across entire stock libraries.
- Track whether output is fully procedural or AI-assisted. Never mislabel AI-assisted outputs. Verify current policies separately per platform and media type before submission. Shutterstock contributor policy may restrict AI-generated submissions; procedural output also requires policy review.

## Output and metadata
Default Windows output: user's Downloads/BackgroundStudio, configurable. Subdirectories images/, videos/, previews/, metadata/, reports/ and per-batch folders. Collision-safe filenames, atomic writes, optional JPG/PNG/TIFF for images where supported, MP4/H.264 for videos initially; add further formats after testing. Configurable high resolution including 4K when hardware permits; do not default to resource-heavy rendering on low-end PC. Metadata CSV/JSON with suggested title, description, keywords, media type, style, seed, settings, generated date, QA status, and provenance. Metadata must be accurate and never claim unsupported uniqueness or sales potential.

## Proposed stack
Python 3.11+; PySide6 desktop UI; NumPy and Pillow for CPU image operations; OpenCV where useful; FFmpeg subprocess for video encoding; SQLite for library/history; pydantic or JSON Schema for style definitions; pytest for tests. Evaluate optional skia/cairo/moderngl or shader-based backends only after CPU-first MVP works. Keep generation workers separate from UI thread. Include environment setup, packaging, and Windows distribution plan.

## Hybrid CPU/GPU Acceleration Architecture (Hardware-Aware Rendering)
1. Automatic Hardware Probing at Startup:
   - Detect all available GPUs (NVIDIA, AMD, Intel, Qualcomm), driver versions, graphics and compute APIs (DirectX/Direct3D, Vulkan, OpenGL, OpenCL, and CUDA where present), and VRAM capacity.
   - Detect hardware video encoding support in FFmpeg (e.g. h264_nvenc, h264_qsv, h264_amf, libx264) separately from rendering acceleration.
2. Modular Rendering-Backend Abstraction:
   - Provide a unified rendering contract (`RenderingBackend`) supporting the optimized CPU backend and future GPU backends (e.g. ModernGL, compute shaders, OpenCL) without changing user-facing workflows.
3. Default Rendering Mode AUTO:
   - Automatically probe and select the best validated GPU rendering backend when available and stable.
   - Default to the optimized CPU backend on systems without dedicated or compatible GPUs.
   - Automatic Graceful CPU Fallback: If GPU initialization, shader compilation, device context, or rendering fails (e.g., driver timeout, device loss, VRAM exhaustion), automatically fall back to the CPU backend, preserve completed files, and report the fallback event to the user.
4. Cross-Vendor & Hardware Independence:
   - Support NVIDIA, AMD, and Intel GPUs via cross-vendor compute/graphics APIs. Never assume CUDA is present.
   - Preserve 100% CPU-only functionality for baseline Windows 10 x64 machines (Intel Core i3 6th Gen, 8GB RAM, integrated graphics).
5. Transparency & Verification:
   - GPU acceleration must never be silently claimed if execution falls back to or runs on CPU. The active backend must be clearly indicated in the UI and job metadata.
   - Visual parity: GPU and CPU implementations must preserve intended aesthetic design. Test acceptable perceptual differences without assuming pixel-identical results.
6. Performance Settings in UI:
   - Rendering Mode: Auto / Prefer GPU / CPU Only
   - Detected hardware: GPU name, driver version, supported APIs, VRAM info
   - Selected active rendering backend & status
   - Automatic CPU Fallback toggle
   - Hardware Video Encoding Preference (Auto / NVENC / QSV / AMF / Software libx264)
   - CPU Thread allocation slider and RAM safety limit
7. Incremental Delivery:
   - Phase 1 implements hardware detection foundations, backend contracts, UI settings, and CPU fallback architecture.
   - Production GPU-accelerated renderers will be introduced incrementally alongside image and video engines in subsequent phases without requiring proprietary SDK downloads or purchases.

## Engineering rules
- Implement incrementally, with explicit phase gates and runnable demonstrations.
- No feature deletion to simplify implementation; mark future features in roadmap and build interfaces for them.
- Preserve project decisions and architectural rationale in docs/DECISIONS.md; maintain docs/ROADMAP.md, docs/PROGRESS.md, docs/TESTING.md and AGENTS.md.
- Use modular folders: app/ui, core/generation, core/styles, core/discovery, core/quality, core/export, core/jobs, infrastructure/db, integrations/gemini, tests, assets.
- Never embed API secrets; environment variables or OS credential store. Do not commit .env.
- Never overwrite generated outputs silently. Handle failures without losing other batch results.
- Provide tests for deterministic output, valid dimensions, file integrity, repeatable seeds, loop continuity, cancellation, memory limits and library counts.
- Ask for approval before destructive operations, dependency choices with major impact, or risky API/cloud costs.

## Delivery phases
Phase 0: inspect repository, propose architecture, dependency audit, detailed milestone plan, risks and acceptance criteria; no implementation until user approves the architecture.
Phase 1: project skeleton, settings, UI shell, database, style schema, navigation, gallery with genuine example assets.
Phase 2: CPU image generation engines, reproducible seeds, image batch export and QA.
Phase 3: time-based animation engine, preview and FFmpeg video output, loop checks.
Phase 4: style discovery, mutation/composition, candidate validation, collection publishing.
Phase 5: optional Gemini API proposal integration with security boundaries.
Phase 6: stock export profiles, metadata, batch history, QA improvements, performance and packaging.

## First Codex task
Read this spec completely. Do not implement everything at once. Produce architecture and phase-by-phase plan, point out open technical decisions, and request user approval before writing production code. Retain every feature in the roadmap even if deferred. Explain progress to the user in simple Sinhala with technical terms in English. Do not fabricate finished features or results.
