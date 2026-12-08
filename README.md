# DeepSync Studio — Local Bilingual Deepfake Talking-Head & Voice-Cloning System

> **Language:** English | [العربية (README-AR.md)](./README-AR.md)

![Version](https://img.shields.io/badge/version-1.1.0-blue)
![Python](https://img.shields.io/badge/python-3.10%20--%203.12-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688)
![License](https://img.shields.io/badge/license-MIT-green)

**DeepSync Studio** is a local-first, bilingual (**Arabic & English**) web application that synthesizes realistic talking-head videos from a **single portrait photo**, a **short reference voice sample** (file upload or live microphone recording), and **text input** in Arabic or English. It clones the speaker's voice, synchronizes lip movements with natural facial motion, and exports a watermarked `MP4` video — running **100% locally** on your machine without sending any media to external servers.

---

## Table of Contents

- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [System Requirements](#system-requirements)
- [Installation & Running](#installation--running)
- [Configuration](#configuration)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Known Limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [Version Information](#version-information)
- [Author & Academic Supervision](#author--academic-supervision)
- [Ethical Use & Disclaimer](#ethical-use--disclaimer)
- [Contributing & Security](#contributing--security)
- [Acknowledgments & References](#acknowledgments--references)
- [License](#license)

---

## Key Features

- **Bilingual Web Interface (`AR` / `EN`):** Instant switching between Arabic (`RTL`) and English (`LTR`) with persistent preference, automatic script language detection, and automatic text-direction adjustment (`RTL`/`LTR`).
- **Face, Mouth & Framing Validation (`YuNet` + 478 Landmarks):**
  - Verifies a single clear, front-facing person with an unobstructed mouth.
  - Rejects missing faces, multiple faces, extreme angles, blurry images, or occluded mouths.
  - Provides automatic head-tilt leveling and studio framing presets: **Studio Portrait (4:5)**, **Square (1:1)**, **Mobile Vertical (9:16)**, **Cinematic Landscape (16:9)**, and **Original**.
- **Audio Quality Gate & Live Recording:**
  - Accepts uploaded audio (`.wav`, `.mp3`, `.m4a`, `.ogg`, `.webm`, `.flac`, `.aac`) or direct browser microphone recording.
  - Rejects silent or corrupted clips and warns on low volume, clipping, or noisy recordings.
- **Cross-Lingual Voice Cloning (`Chatterbox Multilingual TTS`):**
  - Supports **Arabic** and **English** generation out of the box (with the underlying model supporting 23 languages).
  - Supports cross-lingual cloning (e.g., an Arabic voice sample speaking English text, or an English voice sample speaking Arabic text).
  - Includes Arabic text normalization (`services/text_processor.py`) that converts digits, percentages, and punctuation into natural spoken words.
- **High-Precision Lip-Sync & Natural Motion (`Wav2Lip-GAN ONNX`):**
  - Canonical affine face alignment for accurate mouth placement.
  - Hysteresis speech-activity gate for crisp lip movement during speech and natural stillness during pauses.
  - Optional natural eye blinks and subtle head motion synced to speech energy (can be toggled off for a static head/background).
  - Soft facial blending mask that preserves upper-face identity and background sharpness.
- **Privacy-First & Responsible AI:**
  - Ephemeral session storage with automatic cleanup on session end, tab close (`pagehide` beacon), or TTL expiration (`3600s`).
  - Mandatory user consent confirmation before generation.
  - Built-in corner watermark (`مولّد بالذكاء الاصطناعي • AI Generated`) on every exported `MP4`.

---

## System Architecture

```mermaid
flowchart LR
    A[Portrait Image] --> B[Face & Mouth Validator<br/>YuNet + 478 Landmarks]
    B --> C[Studio Framing & Tilt Leveling]
    D[Voice Sample / Mic] --> E[Audio Validator<br/>FFmpeg + RMS/SNR/Clipping]
    E --> F[Clean Reference WAV]
    G[Arabic / English Text] --> H[Text Processor<br/>Lang Detect + Normalization]
    H --> I[Chatterbox Multilingual TTS<br/>24kHz & 16kHz Audio]
    F --> I
    C --> J[Wav2Lip-GAN ONNX<br/>Canonical Alignment + Speech Gate + Motion]
    I --> J
    J --> K[Watermarked MP4<br/>H.264 + AAC]
```

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | `FastAPI`, `Uvicorn`, `Pydantic`, Python `3.10–3.12` |
| **Frontend** | Vanilla `HTML5`, `CSS3`, `JavaScript` (no external build tools required) |
| **Vision & Framing** | `OpenCV` (`YuNet` `face_detection_yunet_2023mar.onnx`), `onnxruntime` (`face_landmarks.onnx` 478-point mesh) |
| **Voice Cloning (TTS)** | `Chatterbox Multilingual TTS` (`ResembleAI/chatterbox`), `PyTorch`, `librosa`, `soundfile`, `num2words` |
| **Lip-Sync & Video** | `Wav2Lip-GAN (ONNX)`, `imageio-ffmpeg` (`H.264` + `AAC`), `Pillow`, `arabic-reshaper`, `python-bidi` |

---

## Project Structure

```text
Projects/
├── .github/
│   ├── ISSUE_TEMPLATE/              # Bug & feature issue forms
│   ├── workflows/ci.yml             # CI: lint, type check, and pytest with coverage
│   ├── dependabot.yml               # Automated dependency updates
│   └── PULL_REQUEST_TEMPLATE.md
├── Models/                         # Local AI weights (gitignored; auto-downloaded if missing)
│   ├── face_detection_yunet_2023mar.onnx
│   ├── face_landmarks.onnx
│   ├── wav2lip_gan.onnx
│   └── chatterbox/
├── services/
│   ├── __init__.py
│   ├── audio_validator.py          # FFmpeg decoding, silence/SNR/clipping checks, WAV prep
│   ├── face_validator.py           # YuNet detection, 478-landmark mouth check, framing
│   ├── lipsync_engine.py           # Wav2Lip-GAN ONNX inference, motion, watermark, MP4 export
│   ├── state_store.py              # Thread-safe in-memory session & job stores (swappable backend)
│   ├── text_processor.py           # AR/EN language detection & Arabic text normalization
│   └── tts_engine.py               # Chatterbox Multilingual TTS wrapper
├── static/
│   ├── app.js                      # Bilingual UI logic (AR/EN), recorder, job polling
│   ├── index.html                  # Single-page studio interface
│   └── styles.css                  # Responsive RTL/LTR studio styling
├── tests/
│   ├── conftest.py                 # Pytest path setup
│   ├── test_acceptance_e2e.py      # End-to-end AR + cross-lingual EN generation test
│   ├── test_api_and_modules.py     # Unit & FastAPI endpoint tests
│   └── test_lipsync_smoke.py       # Face validation & Wav2Lip smoke test
├── .env.example                    # Environment variable template
├── .gitattributes                  # Line-ending normalization
├── .gitignore                      # Excludes venvs, caches, Models/, media outputs
├── .python-version                 # Pinned Python version for uv
├── app.py                          # FastAPI application & session/job manager
├── CHANGELOG.md                    # Release and change history
├── CODE_OF_CONDUCT.md              # Contributor covenant
├── config.py                       # Paths, model repos, framing presets, thresholds
├── CONTRIBUTING.md                 # Contribution & testing guide
├── LICENSE                         # MIT License
├── pyproject.toml                  # Project metadata, version, and tooling config
├── README.md                       # English documentation
├── README-AR.md                    # Arabic documentation
├── requirements.txt                # Python runtime dependencies
├── requirements-dev.txt            # Development & testing tooling
└── SECURITY.md                     # Security & privacy policy
```

---

## System Requirements

| Resource | Minimum | Recommended |
|---|---|---|
| **OS** | Windows 10/11 (64-bit) or Linux | Windows 10/11 (64-bit) |
| **Python** | `3.10` – `3.12` | `3.12` |
| **RAM** | `16 GB` | `32 GB` (for smooth CPU TTS inference) |
| **Free Disk Space** | `6 GB` (venv + model weights) | `10 GB+` |
| **GPU** | Not required (runs on CPU) | Optional: NVIDIA GPU with `>= 6 GB` VRAM (`CUDA SM >= 6.0`) |

> **GPU Note:** Older GPUs or cards with `4 GB` VRAM (e.g., Quadro M2000M) may run out of memory during TTS inference. By default, the app automatically falls back to `CPU` if VRAM is below `5.5 GB` or architecture is older than Pascal. You can override this with `TALKFACE_DEVICE=cuda`.

---

## Installation & Running

### 1. Create a Virtual Environment (Python 3.12) & Install Dependencies

The supported NumPy range is `>=1.26,<2`: the current `chatterbox-tts`
release requires NumPy 1.x on Python 3.10–3.12. NumPy 2 is not supported
until that dependency and the complete audio/video pipeline are validated.

Using `uv` (recommended) or `pip`:

```powershell
# Create virtual environment
uv venv .venv --python 3.12
.\.venv\Scripts\Activate.ps1

# Install dependencies
uv pip install -r requirements.txt
```

*(On Linux/macOS, activate with `source .venv/bin/activate`.)*

### 2. Start the Application

```powershell
python app.py
```

Or via `uvicorn`:

```powershell
uvicorn app:app --host 127.0.0.1 --port 8000
```

Then open your browser at `http://127.0.0.1:8000`.

> **First-Run Model Download:** On the first run only, any missing model weights (`face_detection_yunet_2023mar.onnx`, `face_landmarks.onnx`, `wav2lip_gan.onnx`, and `Chatterbox Multilingual TTS` under `Models/chatterbox/`) are automatically downloaded and stored locally inside the project's `Models/` directory. Afterward, the system operates fully offline/locally.

---

## Configuration

Copy `.env.example` if you want to customize runtime settings via environment variables:

| Variable | Default | Description |
|---|---|---|
| `PORT` | `8000` | HTTP server port when running `python app.py` |
| `TALKFACE_DEVICE` | Auto (`cpu` / `cuda`) | Force compute device (`cpu` or `cuda`) |
| `TALKFACE_MODELS_DIR` | `./Models` | Directory for local AI model weights (`ONNX` & `Chatterbox`) |
| `TALKFACE_SESSIONS_DIR` | `<temp>/talkface_sessions` | Directory for ephemeral session files |
| `HF_HUB_DISABLE_XET` | `1` | Disables Hugging Face Xet transport on Windows to prevent download stalls |
| `HF_TOKEN` | *(unset)* | Optional Hugging Face token for faster/authenticated model downloads |
| `TALKFACE_MAX_CONCURRENT_JOBS` | `1` | Maximum simultaneous generation jobs (returns `429` when the pipeline is busy) |
| `TALKFACE_API_KEY` | *(unset)* | Optional API key protecting `/api/*`; empty disables authentication |
| `TALKFACE_RATE_LIMIT_PER_MINUTE` | `300` | Per-client request rate limit for `/api/*` (`0` disables) |

---

## API Documentation

| Method & Endpoint | Request | Success Response | Error Codes |
|---|---|---|---|
| `GET /` | — | `200 OK` (`text/html`) | — |
| `GET /health` | — | `200 OK` `{"status": "ok", "version": "..."}` | — |
| `GET /ready` | — | `200 OK` readiness, or `503` if model weights are missing | `503` |
| `GET /api/capabilities` | — | `200 OK` JSON (model, device, languages, framing presets) | — |
| `POST /api/session` | — | `200 OK` `{"session_id": "..."}` | — |
| `POST /api/session/{session_id}/image` | Multipart `file`, `framing_mode` | `200 OK` validation & `preview_url` | `400`, `404`, `413` |
| `POST /api/session/{session_id}/reframe` | JSON `{"framing_mode": "..."}` | `200 OK` updated `preview_url` | `400`, `404` |
| `GET /api/session/{session_id}/image-preview` | — | `200 OK` (`image/png`) | `404` |
| `POST /api/session/{session_id}/audio` | Multipart `file` | `200 OK` audio quality & duration | `400`, `404`, `413` |
| `GET /api/session/{session_id}/audio-preview` | — | `200 OK` (`audio/wav`) | `404` |
| `POST /api/detect-language` | JSON `{"text": "..."}` | `200 OK` `detected_language`, `dir`, `confidence` | `422` |
| `POST /api/session/{session_id}/generate` | JSON `text`, `language`, `consent_confirmed`, `sample_language`, `natural_motion` | `200 OK` `{"job_id": "...", "status": "queued"}` | `400`, `404`, `429` |
| `GET /api/jobs/{job_id}` | — | `200 OK` status, progress, `video_url` | `404` |
| `GET /api/jobs/{job_id}/video` | Optional `?download=1` | `200 OK` (`video/mp4`) | `404` |
| `POST /api/jobs/{job_id}/cancel` | — | `200 OK` cancellation requested/status | `404` |
| `POST /api/session/{session_id}/cleanup` | — | `200 OK` `{"cleaned": true}` | — |

---

## Testing

### Lint, Type Check, and Unit Tests

```powershell
# Install runtime + dev dependencies
pip install -r requirements.txt -r requirements-dev.txt

# Lint & type check
ruff check .
mypy app.py config.py services

# Unit & API tests (pytest with coverage)
python -m pytest tests/test_api_and_modules.py -v --cov=config --cov=services --cov=app --cov-report=term-missing
```

The same test can also be run as a plain script:

```powershell
python tests/test_api_and_modules.py
```

### Lip-Sync Smoke & End-to-End Acceptance Tests

```powershell
python tests/test_lipsync_smoke.py
python tests/test_acceptance_e2e.py
```

> **Note:** `test_lipsync_smoke.py` and `test_acceptance_e2e.py` require downloaded AI models in `Models/` and local test media fixtures. `test_api_and_modules.py` runs self-contained without external media fixtures.

---

## Known Limitations

- **Single-speaker & front-facing:** Designed for one clear front-facing person; profile views, heavy occlusion, or multiple faces are rejected by design.
- **Active generation languages:** While `Chatterbox Multilingual TTS` supports 23 languages, the v1 UI and text normalizer target **Arabic (`ar`)** and **English (`en`)** (`MAX_TEXT_LENGTH = 800` characters per clip).
- **CPU synthesis latency:** Without a compatible `>= 6 GB` CUDA GPU, TTS generation runs on CPU and takes longer depending on text length and CPU cores.

---

## Troubleshooting

- **`[Errno 22] Invalid argument` during generation on Windows:** Ensure you are running the latest code (which guards `stderr` for `tqdm` and captures `FFmpeg` pipe errors) and restart `python app.py` after moving or updating `Models/`.
- **Slow or stalled first-run Hugging Face downloads on Windows:** Keep `HF_HUB_DISABLE_XET=1` (enabled by default in `config.py`).
- **CUDA Out-of-Memory on 4 GB GPUs:** Set `TALKFACE_DEVICE=cpu` or rely on the automatic `>= 5.5 GB` VRAM check in `services/tts_engine.py`.

---

## Version Information

- **Current Version:** `1.1.0` (defined in `config.py` as `APP_VERSION`)
- **Changelog:** See [CHANGELOG.md](./CHANGELOG.md)
- **Citation:** See [CITATION.cff](./CITATION.cff)

---

## Author & Academic Supervision

**Developer & Corresponding Author:**
- **Saddam Al-Slfi**¹,²\*
  - **Email:** [saddamalsalfi@qau.edu.ye](mailto:saddamalsalfi@qau.edu.ye)
  - **ORCID:** [0000-0002-4006-0193](https://orcid.org/0000-0002-4006-0193)
  - ¹ Master's Student in Computer Science and Artificial Intelligence, Faculty of Computer and Information Technology, Sana'a University, Sana'a, Yemen.
  - ² Computer and Information Technology Development Unit, Queen Arwa University, Sana'a, Yemen.

**Academic Course & Supervision:**
- **Course:** *Algorithm & Complexity for AI Systems*
- **Supervisor:** **Prof. Abdulmajid Ahmed Al-Khalidi** — Course Instructor (*Algorithm & Complexity for AI Systems*) and Research Supervisor, Faculty of Computer and Information Technology, Sana'a University, Sana'a, Yemen.

---

## Ethical Use & Disclaimer

This software is intended for **educational, research, accessibility, and creative content-creation purposes** with explicit consent from the depicted person and speaker. Do not use this tool to impersonate individuals, spread misinformation, or generate non-consensual media. Every generated video includes a visible AI-generated watermark.

---

## Contributing & Security

- Contribution guidelines: [CONTRIBUTING.md](./CONTRIBUTING.md)
- Privacy & vulnerability reporting: [SECURITY.md](./SECURITY.md)

---

## Acknowledgments & References

- [Chatterbox Multilingual TTS](https://github.com/resemble-ai/chatterbox) (Resemble AI, MIT License)
- [Wav2Lip-GAN ONNX](https://huggingface.co/bluefoxcreation/Wav2lip-Onnx)
- [OpenCV YuNet Face Detector](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)
- [Face Landmarks ONNX](https://huggingface.co/naklitechie/face-landmarks-onnx)
- [FastAPI](https://fastapi.tiangolo.com/) & [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)

---

## License

Licensed under the [MIT License](./LICENSE).


