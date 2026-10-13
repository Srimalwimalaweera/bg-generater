# Testing & Quality Assurance Plan — Background Studio

## 1. Quality Objectives & Philosophy
Background Studio must produce robust, commercially viable procedural assets on low-end hardware without memory exhaustion, thread deadlocks, or non-deterministic behavior.

Testing covers 5 core tiers:
1. **Unit Testing**: Mathematical correctness of generators, Pydantic schemas, database queries.
2. **Determinism Verification**: Cryptographic & perceptual verification that identical seeds produce identical assets.
3. **Hardware & Memory Profiling**: Enforcing RAM bounds (< 750MB peak) on CPU-only 8GB RAM baseline.
4. **Automated QA Gates**: Perceptual hash distance, banding detection, luminance clipping, and seamless video loop continuity.
5. **UI & Thread Safety**: Non-blocking main thread, cooperative cancellation responsiveness, and thumbnail autoplay concurrency limits.

---

## 2. Test Suites Specification

### 2.1 Determinism & Seed Reproducibility Suite (`tests/test_determinism.py`)
- **Objective**: Guarantee that procedural backgrounds are strictly reproducible from seed.
- **Verification Method**:
  ```python
  # Given same style, seed, and resolution
  img_a = render_image(style="aurora_waves", seed=42891, width=1920, height=1080)
  img_b = render_image(style="aurora_waves", seed=42891, width=1920, height=1080)
  
  # Assert bitwise pixel identity
  np.testing.assert_array_equal(img_a, img_b)
  
  # Assert distinct seeds produce distinct perceptual hashes
  img_c = render_image(style="aurora_waves", seed=99999, width=1920, height=1080)
  assert hamming_distance(phash(img_a), phash(img_c)) >= 12
  ```

---

### 2.2 Low-End PC Memory & Streaming Suite (`tests/test_memory_bounds.py`)
- **Objective**: Ensure video generation never accumulates uncompressed frames in memory.
- **Verification Method**:
  - Render a 5-second 4K video (300 frames) while tracking process memory via `tracemalloc` and `psutil`.
  - **Pass Threshold**: Peak memory consumption during rendering must remain strictly below **500 MB RAM**.
- **Sinhala Note (සිංහල සටහන)**:
  > 4K Video එකක් render වන සම්පූර්ණ කාලය පුරාම RAM භාවිතය 500MB සීමාව නොඉක්මවන බවට ස්වයංක්‍රීය test එකක් මඟින් තහවුරු කරයි.

---

### 2.3 Video Seamless Loop Continuity Suite (`tests/test_loop_continuity.py`)
- **Objective**: Ensure motion backgrounds loop smoothly without visual stutter or jump cuts.
- **Verification Method**:
  - Extract Frame $0$ and Frame $N-1$ from rendered MP4 video.
  - Calculate Structural Similarity Index (SSIM) and Mean Squared Error (MSE).
  - **Pass Threshold**: $\text{SSIM} \ge 0.96$ and $\text{MSE} \le 15.0$ across loop boundaries.

---

### 2.4 Duplicate & Near-Duplicate Rejection Suite (`tests/test_duplicate_rejection.py`)
- **Objective**: Prevent batches from outputting visual twins.
- **Verification Method**:
  - Compute 64-bit `pHash`, `dHash`, and `colorhash`.
  - Synthetic test: Feed near-duplicate image pair (slight noise shift) $\to$ system must flag/reject candidate.
  - Diverse test: Feed visually distinct outputs $\to$ system accepts.

---

### 2.5 Safe Expression DSL Security Suite (`tests/test_dsl_security.py`)
- **Objective**: Verify that AI or procedural formulas cannot exploit code execution vulnerabilities.
- **Verification Method**:
  - Test dangerous strings:
    - `"__import__('os').system('calc')"` $\to$ **Must throw ParseSecurityError**
    - `"eval('1+1')"` $\to$ **Must throw ParseSecurityError**
    - `"[x for x in ().__class__.__bases__[0].__subclasses__()]"` $\to$ **Must throw ParseSecurityError**
  - Test valid mathematical expressions:
    - `"sin(x * 0.05 + t) * cos(y * 0.05) + noise2d(x, y)"` $\to$ **Must parse and evaluate cleanly**.

---

### 2.6 Viewport Autoplay Thumbnail Concurrency Suite (`tests/test_thumbnail_manager.py`)
- **Objective**: Ensure the Video Styles gallery does not play unlimited thumbnails simultaneously.
- **Verification Method**:
  - Simulate gallery with 50 cards visible in virtual model.
  - Query active media players:
  - **Pass Threshold**: Exactly $\le 3$ active player instances running simultaneously. Cards scrolled out of bounds must transition to `Paused`/`Idle` within 100ms.

---

### 2.7 UI Cancellation & Responsiveness Suite (`tests/test_job_cancellation.py`)
- **Objective**: Ensure the user can stop or pause a 100-item batch immediately without hanging the app.
- **Verification Method**:
  - Start 50-item batch render.
  - Emit Cancel Signal.
  - **Pass Threshold**: Background worker thread halts processing within **500 ms**; unfinished jobs gracefully marked as `Cancelled` in SQLite database.

---

### 2.8 Hardware Probing & Capability Detection Suite (`tests/test_hardware_detection.py`)
- **Objective**: Accurately detect GPU devices, drivers, graphics/compute APIs, and FFmpeg video encoders on Windows 10/11 x64.
- **Verification Method**:
  - Probes system graphics adapter(s) via WMI / DXGI / PySide6 Qt GUI.
  - Probes FFmpeg encoder codec list (`ffmpeg -encoders`).
  - Tests CPU-only fallback when no compatible GPU exists.
  - **Pass Threshold**: Probing executes in $< 1000$ ms without errors; correctly identifies CPU thread count and GPU information.

---

### 2.9 Rendering Backend Contract & Automatic CPU Fallback Suite (`tests/test_backend_fallback.py`)
- **Objective**: Ensure rendering engine gracefully handles GPU failures, device loss, or out-of-memory errors by falling back to CPU.
- **Verification Method**:
  - Mock a GPU backend failure (simulate `DeviceLostException` or memory error).
  - Invoke `FallbackManager.render_with_fallback()`.
  - Assert that execution seamlessly switches to `CPUBackend`.
  - Assert that a fallback event is recorded in the job ledger and never falsely claims GPU completion.
  - Assert visual output validity of the CPU fallback render.

---

## 3. Running Automated Tests

```bash
# Activate virtual environment
.venv\Scripts\activate

# Run complete automated test suite (Phase 1 & Phase 2)
pytest -v

# Run generator validation suite (12 procedural styles)
pytest tests/test_all_generators.py -v

# Run automated QA pipeline tests (duplicate, banding, clipping)
pytest tests/test_qa_pipeline.py -v

# Run asynchronous batch worker and cancellation tests
pytest tests/test_batch_worker.py -v
```

### Current Test Suite Status
- **Total Tests**: **67 tests**
- **Pass Rate**: **100% (67 passed in 17.79s)**
- **Coverage**:
  - `tests/test_all_generators.py` (26 tests): Output contract, bitwise determinism, seed variations across all 12 styles.
  - `tests/test_qa_pipeline.py` (5 tests): pHash/dHash/colorhash signatures, twin duplicate gating, highlight/shadow clipping, Laplacian banding detection, full QA pipeline verdict orchestration.
  - `tests/test_batch_worker.py` (2 tests): Async batch synthesis, atomic file exports, thumbnail generation, SQLite job and media cataloging, cooperative cancellation token.
  - `tests/test_backend_fallback.py` (3 tests): CPU backend contract, automatic GPU fallback on driver error, CPU-only mode enforcement.
  - `tests/test_database.py` (4 tests): Migrations, live counts, favorites, settings repository.
  - `tests/test_generators.py` (21 tests): Phase 1 generators output shapes, determinism, seed diversity, loop continuity.
  - `tests/test_hardware_detection.py` (3 tests): GPU profiling, API detection, FFmpeg executable detection.
  - `tests/test_style_schema.py` (2 tests): Pydantic schema serialization and validation.

