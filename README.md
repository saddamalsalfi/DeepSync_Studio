# DeepSync Studio — Local Bilingual Deepfake Talking-Head & Voice-Cloning System

> **Language:** English | [العربية (README-AR.md)](./README-AR.md)

**DeepSync Studio** is a local-first, bilingual (**Arabic & English**) web application that synthesizes realistic talking-head videos from a **single portrait photo**, a **short reference voice sample** (file upload or live microphone recording), and **text input** in Arabic or English. It clones the speaker's voice, synchronizes lip movements with natural facial motion, and exports a watermarked `MP4` video — running **100% locally** on your machine without sending any media to external servers.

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
  - Ephemeral session storage with automatic cleanup on session end, tab close (`pagehide` beacon), or TTL expiration.
  - Mandatory user consent confirmation before generation.
  - Built-in corner watermark (`مولّد بالذكاء الاصطناعي • AI Generated`) on every exported `MP4`.

---

## How It Works (Architecture & Pipeline)

```text
[Portrait Image] ──► Face & Mouth Validator (YuNet + 478 Landmarks) ──► Studio Framing & Tilt Leveling
                                                                                  │
[Voice Sample]   ──► Audio Validator (RMS, SNR, Clipping, Resample) ──► Speaker Reference (WAV)
                                                                                  │
[Arabic/EN Text] ──► Text Processor (Lang Detect + Number/Symbol Norm) ──► Chatterbox TTS (24kHz / 16kHz)
                                                                                  │
                                                                                  ▼
                  [Watermarked MP4 (H.264 + AAC)] ◄── Wav2Lip-GAN ONNX + Natural Motion + Soft Mask
```

### Project Structure

| Path | Responsibility |
|---|---|
| `app.py` | FastAPI server, session lifecycle, background job runner, and REST API endpoints |
| `config.py` | Model URLs/repos, framing presets, validation thresholds, and runtime environment settings |
| `services/face_validator.py` | YuNet face detection, 478-landmark mouth occlusion check, and studio portrait framing |
| `services/audio_validator.py` | FFmpeg decoding, silence/SNR/clipping checks, and clean WAV preparation |
| `services/text_processor.py` | Arabic/English language detection and Arabic number/percentage/punctuation normalization |
| `services/tts_engine.py` | Chatterbox Multilingual TTS wrapper with cross-lingual voice cloning |
| `services/lipsync_engine.py` | Wav2Lip-GAN ONNX inference, speech gate, eye blinks/head motion, AI watermark, and MP4 encoding |
| `static/` | Bilingual frontend (`index.html`, `styles.css`, `app.js`) with zero external build dependencies |
| `tests/` | Unit, API, lip-sync smoke, and end-to-end acceptance tests |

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

Then open your browser at:
`http://127.0.0.1:8000`

> **First-Run Model Download:** On the first run only, any missing model weights (`face_detection_yunet_2023mar.onnx`, `face_landmarks.onnx`, `wav2lip_gan.onnx`, and `Chatterbox Multilingual TTS` under `Models/chatterbox/`) are automatically downloaded and stored locally inside the project's `Models/` directory. Afterward, the system operates fully offline/locally.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `PORT` | `8000` | HTTP server port when running `python app.py` |
| `TALKFACE_DEVICE` | Auto (`cpu` / `cuda`) | Force compute device (`cpu` or `cuda`) |
| `TALKFACE_MODELS_DIR` | `./Models` | Directory for local AI model weights (`ONNX` & `Chatterbox`) |
| `TALKFACE_SESSIONS_DIR` | `<temp>/talkface_sessions` | Directory for ephemeral session files |
| `HF_HUB_DISABLE_XET` | `1` | Disables Hugging Face Xet transport on Windows to prevent download stalls |

---

## API Overview

- `GET /` — Serves the bilingual web studio UI
- `GET /api/capabilities` — Returns TTS model info, compute device, supported languages, and framing presets
- `POST /api/session` — Creates an ephemeral session
- `POST /api/session/{session_id}/image` — Validates face/mouth and applies studio framing
- `POST /api/session/{session_id}/reframe` — Re-applies framing preset on the uploaded image
- `POST /api/session/{session_id}/audio` — Validates and normalizes reference voice audio
- `POST /api/detect-language` — Detects Arabic/English script language and direction
- `POST /api/session/{session_id}/generate` — Starts async TTS + lip-sync MP4 generation job
- `GET /api/jobs/{job_id}` — Polls job progress and status
- `GET /api/jobs/{job_id}/video` — Streams or downloads the generated `MP4`
- `POST /api/session/{session_id}/cleanup` — Deletes all temporary session artifacts

---

## Testing

### Unit, API, and Lip-Sync Smoke Tests

```powershell
python tests/test_api_and_modules.py
python tests/test_lipsync_smoke.py
```

### End-to-End Acceptance Test (Arabic + Cross-Lingual English)

```powershell
python tests/test_acceptance_e2e.py
```

Verifies face/mouth validation, audio silence rejection, Arabic speech generation (*"مرحبًا بكم، نبدأ اليوم تجربة جديدة"*), and cross-lingual English generation (*"Welcome everyone. Today we begin a new experiment."*) with matching duration and AI watermark.

---

## Ethical Use & Disclaimer

This software is intended for **educational, research, accessibility, and creative content-creation purposes** with explicit consent from the depicted person and speaker. Do not use this tool to impersonate individuals, spread misinformation, or generate non-consensual media. Every generated video includes a visible AI-generated watermark.

---

## License

Licensed under the [MIT License](./LICENSE).

