# Changelog

All notable changes to **DeepSync Studio** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- Test Python 3.10–3.12 with NumPy 1.26.4 in CI and check installed dependencies.
- Retain the NumPy 1.x upper bound required by Chatterbox on supported Python versions.
- Add numerical regression checks for Wav2Lip audio preprocessing.

## [1.1.0] - 2026-12-08

### Added
- Engineering tooling (`pyproject.toml`, `requirements-dev.txt`, `.python-version`) with `ruff`, `mypy`, and `pytest` configuration.
- Extended GitHub Actions CI (lint, informational type check, and `pytest` with coverage) plus `dependabot.yml`, `CODE_OF_CONDUCT.md`, and issue/PR templates.
- `GET /health` liveness endpoint reporting `status` and `version`.
- `GET /ready` readiness probe, a job cancellation endpoint (`POST /api/jobs/{job_id}/cancel`), per-request `X-Request-ID` logging, and baseline HTTP security headers.
- Concurrency limit via `TALKFACE_MAX_CONCURRENT_JOBS` (returns `429` when the pipeline is busy).
- Optional API-key authentication (`TALKFACE_API_KEY`), per-client rate limiting (`TALKFACE_RATE_LIMIT_PER_MINUTE`), and early-terminating upload size limits (`413`).
- Swappable `SessionStore`/`JobStore` state abstraction (`services/state_store.py`) and enriched OpenAPI metadata (title, contact, license, and endpoint tags).
- Studio UI accessibility improvements (`role="status"`, `aria-live="polite"`, and descriptive `aria-label`s).
- Bilingual English and Arabic UI switcher (`RTL`/`LTR`) with persistent preference and refreshed studio visual identity.
- Comprehensive English (`README.md`) and Arabic (`README-AR.md`) documentation, `CITATION.cff`, `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `.env.example`, `.gitignore`, `.gitattributes`, and GitHub Actions CI workflow.
- Local `Models/` directory storage for YuNet, 478-landmark ONNX, Wav2Lip-GAN ONNX, and Chatterbox Multilingual TTS weights.

### Changed
- Single version source of truth (`config.APP_VERSION`) used by the FastAPI app and `pyproject.toml`.
- Typed `FRAMING_PRESETS` via a `FramingPreset` `TypedDict` and removed a dead branch in `text_processor.py`.

### Fixed
- Guarded Windows `stderr` streams during `Chatterbox` generation and surfaced `FFmpeg` pipe errors to prevent `[Errno 22] Invalid argument` failures.

## [1.0.0] - 2026-12-07

### Added
- FastAPI backend (`app.py`) with ephemeral session lifecycle, async generation jobs, and MP4 streaming/download.
- Face and mouth occlusion validation (`YuNet` + 478 landmarks) with studio framing presets (`smart_portrait`, `square`, `vertical`, `landscape`, `original`).
- Reference audio validation (`FFmpeg`, silence/SNR/clipping checks) and live microphone recording support.
- Arabic/English language detection, Arabic number/symbol normalization (`services/text_processor.py`), and cross-lingual voice cloning via `Chatterbox Multilingual TTS`.
- `Wav2Lip-GAN (ONNX)` lip-sync with canonical alignment, hysteresis speech gate, optional natural eye blinks/head motion, and AI-generated corner watermark.
