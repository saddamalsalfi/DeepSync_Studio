"""Unit and integration tests for text processing, audio validation, face validation, and FastAPI endpoints."""

from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import app
from services.audio_validator import validate_and_prepare_audio
from services.text_processor import analyze_and_normalize, detect_language


def _write_test_wav(path: Path, samples: np.ndarray, sr: int = 24000) -> None:
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def test_language_detection_and_normalization() -> None:
    lang_ar, conf_ar, _, _ = detect_language("مرحبًا بكم، نبدأ اليوم تجربة جديدة")
    assert lang_ar == "ar" and conf_ar > 0.9

    lang_en, conf_en, _, _ = detect_language("Welcome everyone. Today we begin a new experiment.")
    assert lang_en == "en" and conf_en > 0.9

    res_ar = analyze_and_normalize("الاجتماع عام 2026 بنسبة 50% مع ٣ مشاركين", "ar")
    assert "2026" not in res_ar.normalized_text
    assert "%" not in res_ar.normalized_text
    assert "٣" not in res_ar.normalized_text
    assert "بالمئة" in res_ar.normalized_text

    res_en = analyze_and_normalize("We have 15 items in 2026.", "en")
    assert "fifteen" in res_en.normalized_text.lower()


def test_audio_validation_rejects_silence_and_accepts_speech(tmp_path: Path) -> None:
    silent_in = tmp_path / "silent.wav"
    silent_out = tmp_path / "silent_clean.wav"
    _write_test_wav(silent_in, np.zeros(24000 * 4, dtype=np.float32))
    res_silent = validate_and_prepare_audio(silent_in, silent_out)
    assert res_silent.valid is False
    assert "صامت" in res_silent.message_ar

    # Simulated speech-like modulated signal (6 seconds)
    t = np.linspace(0, 6.0, 24000 * 6, endpoint=False, dtype=np.float32)
    envelope = (0.5 + 0.5 * np.sin(2 * np.pi * 2.5 * t))
    speech_sim = 0.25 * envelope * (np.sin(2 * np.pi * 180 * t) + 0.5 * np.sin(2 * np.pi * 360 * t))
    good_in = tmp_path / "good.wav"
    good_out = tmp_path / "good_clean.wav"
    _write_test_wav(good_in, speech_sim)
    res_good = validate_and_prepare_audio(good_in, good_out)
    assert res_good.valid is True
    assert res_good.duration_sec >= 5.9
    assert good_out.exists()


def test_api_session_lifecycle_and_validation_guards(tmp_path: Path) -> None:
    with TestClient(app) as client:
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert 'dir="rtl"' in r_home.text

        r_cap = client.get("/api/capabilities")
        assert r_cap.status_code == 200
        cap = r_cap.json()
        assert cap["total_supported_languages"] == 23
        assert len(cap["additional_languages"]) == 21

        r_sess = client.post("/api/session")
        assert r_sess.status_code == 200
        sid = r_sess.json()["session_id"]

        # Blank image (no face) must be rejected cleanly
        blank_png = tmp_path / "blank.png"
        from PIL import Image
        Image.new("RGB", (320, 320), (200, 200, 200)).save(blank_png)
        with open(blank_png, "rb") as f:
            r_img = client.post(f"/api/session/{sid}/image", files={"file": ("blank.png", f, "image/png")})
        assert r_img.status_code == 200
        assert r_img.json()["valid"] is False
        assert r_img.json()["face_count"] == 0

        # Generate without consent must return 400
        r_gen = client.post(
            f"/api/session/{sid}/generate",
            json={"text": "مرحبًا", "language": "ar", "consent_confirmed": False},
        )
        assert r_gen.status_code == 400

        # Cleanup session
        r_clean = client.post(f"/api/session/{sid}/cleanup")
        assert r_clean.status_code == 200
        assert r_clean.json()["cleaned"] is True


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        test_language_detection_and_normalization()
        print("[PASS] test_language_detection_and_normalization")
        test_audio_validation_rejects_silence_and_accepts_speech(tp)
        print("[PASS] test_audio_validation_rejects_silence_and_accepts_speech")
        test_api_session_lifecycle_and_validation_guards(tp)
        print("[PASS] test_api_session_lifecycle_and_validation_guards")
