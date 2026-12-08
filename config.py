"""Application configuration, paths, and runtime limits."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import TypedDict

APP_VERSION = "1.1.0"
__version__ = APP_VERSION

# Disable hf-xet by default on Windows environments where CAS/Xet stalls.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

# Store downloaded models inside the project's local Models/ folder by default
# (override with TALKFACE_MODELS_DIR if needed), while keeping ephemeral session files in temp.
MODELS_CACHE_DIR = Path(
    os.getenv("TALKFACE_MODELS_DIR", BASE_DIR / "Models")
)
CHATTERBOX_MODEL_DIR = MODELS_CACHE_DIR / "chatterbox"
CHATTERBOX_REQUIRED_FILES = (
    "ve.pt",
    "t3_mtl23ls_v2.safetensors",
    "s3gen.pt",
    "grapheme_mtl_merged_expanded_v1.json",
    "conds.pt",
    "Cangjie5_TC.json",
)
os.environ.setdefault("HF_HOME", str(MODELS_CACHE_DIR / "huggingface"))

SESSIONS_ROOT_DIR = Path(
    os.getenv("TALKFACE_SESSIONS_DIR", Path(tempfile.gettempdir()) / "talkface_sessions")
)

FACE_DETECTOR_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)
FACE_DETECTOR_PATH = MODELS_CACHE_DIR / "face_detection_yunet_2023mar.onnx"

FACE_LANDMARKS_HF_REPO = "naklitechie/face-landmarks-onnx"
FACE_LANDMARKS_FILENAME = "face_landmarks.onnx"
FACE_LANDMARKS_PATH = MODELS_CACHE_DIR / FACE_LANDMARKS_FILENAME

WAV2LIP_HF_REPO = "bluefoxcreation/Wav2lip-Onnx"
WAV2LIP_FILENAME = "wav2lip_gan.onnx"
WAV2LIP_MODEL_PATH = MODELS_CACHE_DIR / WAV2LIP_FILENAME

class FramingPreset(TypedDict):
    """Structured definition of a studio framing preset."""

    size: tuple[int, int] | None
    label_ar: str
    eye_y_ratio: float
    face_h_ratio: float


# Professional video framing presets (width, height) — None keeps original proportions
FRAMING_PRESETS: dict[str, FramingPreset] = {
    "smart_portrait": {"size": (720, 896), "label_ar": "بورتريه احترافي (4:5) — موصى به", "eye_y_ratio": 0.36, "face_h_ratio": 0.34},
    "square": {"size": (768, 768), "label_ar": "مربع متوازن (1:1)", "eye_y_ratio": 0.37, "face_h_ratio": 0.36},
    "vertical": {"size": (720, 1280), "label_ar": "عمودي للجوال (9:16)", "eye_y_ratio": 0.34, "face_h_ratio": 0.28},
    "landscape": {"size": (1280, 720), "label_ar": "أفقي سينمائي (16:9)", "eye_y_ratio": 0.35, "face_h_ratio": 0.38},
    "original": {"size": None, "label_ar": "أبعاد الصورة الأصلية", "eye_y_ratio": 0.36, "face_h_ratio": 0.35},
}

# Audio & TTS constraints (grounded in ChatterboxMultilingualTTS ENC_COND_LEN=6s, DEC_COND_LEN=10s)
TTS_RECOMMENDED_MIN_SEC = 6.0
TTS_RECOMMENDED_MAX_SEC = 15.0
AUDIO_MIN_VALID_SEC = 2.5
AUDIO_SILENT_RMS_THRESHOLD = 0.006
AUDIO_LOW_RMS_THRESHOLD = 0.015
AUDIO_CLIPPING_RATIO_THRESHOLD = 0.015
AUDIO_MIN_ACTIVE_SPEECH_SEC = 1.0
AUDIO_MIN_SNR_DB = 8.0

# Face validation thresholds
FACE_MIN_WIDTH_PX = 80
FACE_MIN_HEIGHT_PX = 80
FACE_MIN_BLUR_LAPLACIAN = 25.0

# Video generation settings
TARGET_FPS = 25.0
MAX_TEXT_LENGTH = 800
# Limit simultaneous heavy generation jobs (models already serialize on internal locks).
MAX_CONCURRENT_JOBS = int(os.getenv("TALKFACE_MAX_CONCURRENT_JOBS", "1"))
# Optional API key protecting the /api/* surface when exposed beyond localhost (empty = no auth).
API_KEY = os.getenv("TALKFACE_API_KEY", "").strip()
# Per-client request rate limit (requests/minute) for /api/* endpoints; 0 disables.
RATE_LIMIT_PER_MINUTE = int(os.getenv("TALKFACE_RATE_LIMIT_PER_MINUTE", "300"))
SESSION_TTL_SECONDS = 3600  # 1 hour automatic stale-session cleanup

# Primary v1 languages supported in the UI selector
PRIMARY_LANGUAGES = {
    "ar": {"code": "ar", "name_ar": "العربية", "name_en": "Arabic", "dir": "rtl"},
    "en": {"code": "en", "name_ar": "الإنجليزية", "name_en": "English", "dir": "ltr"},
}

# Arabic display names for all languages supported by ChatterboxMultilingualTTS
LANGUAGE_ARABIC_NAMES = {
    "ar": "العربية",
    "da": "الدنماركية",
    "de": "الألمانية",
    "el": "اليونانية",
    "en": "الإنجليزية",
    "es": "الإسبانية",
    "fi": "الفنلندية",
    "fr": "الفرنسية",
    "he": "العبرية",
    "hi": "الهندية",
    "it": "الإيطالية",
    "ja": "اليابانية",
    "ko": "الكورية",
    "ms": "الملايوية",
    "nl": "الهولندية",
    "no": "النرويجية",
    "pl": "البولندية",
    "pt": "البرتغالية",
    "ru": "الروسية",
    "sv": "السويدية",
    "sw": "السواحيلية",
    "tr": "التركية",
    "zh": "الصينية",
}
