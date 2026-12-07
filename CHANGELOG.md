# Changelog

All notable changes to **DeepSync Studio** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Bilingual English and Arabic UI switcher (`RTL`/`LTR`) with persistent preference and refreshed studio visual identity.
- Comprehensive English (`README.md`) and Arabic (`README-AR.md`) documentation, `CITATION.cff`, `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `.env.example`, `.gitignore`, `.gitattributes`, and GitHub Actions CI workflow.
- Local `Models/` directory storage for YuNet, 478-landmark ONNX, Wav2Lip-GAN ONNX, and Chatterbox Multilingual TTS weights.

### Fixed
- Guarded Windows `stderr` streams during `Chatterbox` generation and surfaced `FFmpeg` pipe errors to prevent `[Errno 22] Invalid argument` failures.

## [1.0.0]

### Added
- FastAPI backend (`app.py`) with ephemeral session lifecycle, async generation jobs, and MP4 streaming/download.
- Face and mouth occlusion validation (`YuNet` + 478 landmarks) with studio framing presets (`smart_portrait`, `square`, `vertical`, `landscape`, `original`).
- Reference audio validation (`FFmpeg`, silence/SNR/clipping checks) and live microphone recording support.
- Arabic/English language detection, Arabic number/symbol normalization (`services/text_processor.py`), and cross-lingual voice cloning via `Chatterbox Multilingual TTS`.
- `Wav2Lip-GAN (ONNX)` lip-sync with canonical alignment, hysteresis speech gate, optional natural eye blinks/head motion, and AI-generated corner watermark.
