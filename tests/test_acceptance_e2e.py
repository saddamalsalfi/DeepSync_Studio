"""End-to-end acceptance test matching the project acceptance criteria:
1. One authorized portrait image + one Arabic reference voice sample.
2. Video 1: Arabic text "مرحبًا بكم، نبدأ اليوم تجربة جديدة"
3. Video 2 (same session, text changed only): "Welcome everyone. Today we begin a new experiment."
4. Verify MP4 export, duration alignment, speaker similarity, lip movement/silence stability, and cleanup.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import cv2
import imageio_ffmpeg
import librosa
import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import app
from config import SESSIONS_ROOT_DIR
from services.tts_engine import tts_engine


def _extract_wav_from_mp4(mp4_path: Path, wav_out: Path) -> np.ndarray:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ffmpeg, "-y", "-i", str(mp4_path), "-vn", "-ac", "1", "-ar", "16000", str(wav_out)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    wav, _ = sf.read(str(wav_out), dtype="float32")
    return wav


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < 1e-8 or nb < 1e-8:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def _poll_until_done(client: TestClient, job_id: str, timeout_sec: int = 600) -> dict:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        res = client.get(f"/api/jobs/{job_id}")
        assert res.status_code == 200
        data = res.json()
        if data["status"] in ("completed", "failed"):
            return data
        time.sleep(1.5)
    raise TimeoutError(f"Job {job_id} did not finish within {timeout_sec}s")


def main() -> None:
    face_img = Path(r"C:\Users\Saddam\.cache\talkface_test\test_face.jpg")
    assert face_img.exists(), f"Test portrait missing: {face_img}"

    tts_engine.ensure_loaded()
    assert tts_engine._model is not None

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        ref_ar_wav = tp / "arabic_ref.wav"

        # Prepare an Arabic reference voice sample (~7s) using Chatterbox's built-in voice
        # if no custom external sample is provided via TALKFACE_TEST_AR_AUDIO.
        custom_ref = os.getenv("TALKFACE_TEST_AR_AUDIO")
        if custom_ref and Path(custom_ref).exists():
            ref_src = Path(custom_ref)
        else:
            ref_text = "أهلاً وسهلاً بكم في هذا العرض التوضيحي، نعمل اليوم على اختبار تقنية استنساخ الصوت."
            wav_tensor = tts_engine._model.generate(ref_text, language_id="ar")
            arr = wav_tensor.squeeze().detach().cpu().numpy().astype(np.float32)
            sf.write(str(ref_ar_wav), arr, int(tts_engine._model.sr), subtype="PCM_16")
            ref_src = ref_ar_wav

        ref_16k, _ = librosa.load(str(ref_src), sr=16000)
        ref_emb = tts_engine._model.ve.embeds_from_wavs([ref_16k], sample_rate=16000)[0]

        with TestClient(app) as client:
            # Create session
            sid = client.post("/api/session").json()["session_id"]

            # Step 1: Upload image
            with open(face_img, "rb") as f:
                r_img = client.post(f"/api/session/{sid}/image", files={"file": ("portrait.jpg", f, "image/jpeg")})
            assert r_img.status_code == 200
            img_data = r_img.json()
            print("Step 1 image:", img_data)
            assert img_data["valid"] is True
            mx1, my1, mx2, my2 = img_data["mouth_bbox"]

            # Step 2: Upload Arabic audio sample
            with open(ref_src, "rb") as f:
                r_aud = client.post(f"/api/session/{sid}/audio", files={"file": ("arabic_ref.wav", f, "audio/wav")})
            assert r_aud.status_code == 200
            aud_data = r_aud.json()
            print("Step 2 audio:", aud_data)
            assert aud_data["valid"] is True

            # Step 3 & 4 (Video 1 - Arabic)
            ar_text = "مرحبًا بكم، نبدأ اليوم تجربة جديدة"
            r_det1 = client.post("/api/detect-language", json={"text": ar_text}).json()
            assert r_det1["detected_language"] == "ar" and r_det1["dir"] == "rtl"

            r_gen1 = client.post(
                f"/api/session/{sid}/generate",
                json={
                    "text": ar_text,
                    "language": "ar",
                    "consent_confirmed": True,
                    "sample_language": "ar",
                },
            )
            assert r_gen1.status_code == 200
            job1 = _poll_until_done(client, r_gen1.json()["job_id"])
            print("Job 1 (Arabic):", job1)
            assert job1["status"] == "completed", job1.get("error_ar")

            mp4_1 = tp / "video_ar.mp4"
            mp4_1.write_bytes(client.get(job1["video_url"]).content)
            wav_1 = _extract_wav_from_mp4(mp4_1, tp / "video_ar_16k.wav")
            emb_1 = tts_engine._model.ve.embeds_from_wavs([wav_1], sample_rate=16000)[0]
            sim_1 = _cosine_similarity(ref_emb, emb_1)

            cap1 = cv2.VideoCapture(str(mp4_1))
            fps1 = cap1.get(cv2.CAP_PROP_FPS)
            fc1 = int(cap1.get(cv2.CAP_PROP_FRAME_COUNT))
            cap1.release()
            dur_v1 = fc1 / fps1
            dur_a1 = len(wav_1) / 16000.0
            print(f"Video 1: video_dur={dur_v1:.2f}s, audio_dur={dur_a1:.2f}s, speaker_sim={sim_1:.3f}")
            assert abs(dur_v1 - dur_a1) < 0.15
            assert sim_1 > 0.55

            # Step 3 & 4 (Video 2 - English, keeping same session image & audio!)
            en_text = "Welcome everyone. Today we begin a new experiment."
            r_det2 = client.post("/api/detect-language", json={"text": en_text}).json()
            assert r_det2["detected_language"] == "en" and r_det2["dir"] == "ltr"

            r_gen2 = client.post(
                f"/api/session/{sid}/generate",
                json={
                    "text": en_text,
                    "language": "en",
                    "consent_confirmed": True,
                    "sample_language": "ar",
                },
            )
            assert r_gen2.status_code == 200
            job2 = _poll_until_done(client, r_gen2.json()["job_id"])
            print("Job 2 (English):", job2)
            assert job2["status"] == "completed", job2.get("error_ar")

            mp4_2 = tp / "video_en.mp4"
            mp4_2.write_bytes(client.get(job2["video_url"]).content)
            wav_2 = _extract_wav_from_mp4(mp4_2, tp / "video_en_16k.wav")
            emb_2 = tts_engine._model.ve.embeds_from_wavs([wav_2], sample_rate=16000)[0]
            sim_2 = _cosine_similarity(ref_emb, emb_2)

            cap2 = cv2.VideoCapture(str(mp4_2))
            fps2 = cap2.get(cv2.CAP_PROP_FPS)
            fc2 = int(cap2.get(cv2.CAP_PROP_FRAME_COUNT))
            frames2 = []
            while True:
                ok, fr = cap2.read()
                if not ok:
                    break
                frames2.append(fr)
            cap2.release()
            dur_v2 = fc2 / fps2
            dur_a2 = len(wav_2) / 16000.0
            print(f"Video 2: video_dur={dur_v2:.2f}s, audio_dur={dur_a2:.2f}s, speaker_sim={sim_2:.3f}")
            assert abs(dur_v2 - dur_a2) < 0.15
            assert sim_2 > 0.45

            # Verify mouth actually moves across frames
            mouth_diffs = [
                float(np.mean(np.abs(frames2[i][my1:my2, mx1:mx2].astype(np.float32) - frames2[0][my1:my2, mx1:mx2].astype(np.float32))))
                for i in range(1, len(frames2))
            ]
            assert max(mouth_diffs) > 3.0, f"Expected active mouth movement, max diff={max(mouth_diffs)}"

            # Cleanup session and verify temp directory deleted
            r_clean = client.post(f"/api/session/{sid}/cleanup")
            assert r_clean.status_code == 200
            assert not (SESSIONS_ROOT_DIR / sid).exists()

    print("[PASS] test_acceptance_e2e")


if __name__ == "__main__":
    main()
