"""Audio decoding, quality validation, and reference sample preparation."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
import soundfile as sf

from config import (
    AUDIO_CLIPPING_RATIO_THRESHOLD,
    AUDIO_LOW_RMS_THRESHOLD,
    AUDIO_MIN_ACTIVE_SPEECH_SEC,
    AUDIO_MIN_SNR_DB,
    AUDIO_MIN_VALID_SEC,
    AUDIO_SILENT_RMS_THRESHOLD,
    TTS_RECOMMENDED_MAX_SEC,
    TTS_RECOMMENDED_MIN_SEC,
)


@dataclass
class AudioValidationResult:
    valid: bool
    quality_level: str  # "good" | "warning" | "error"
    message_ar: str
    warnings_ar: list[str]
    duration_sec: float = 0.0
    active_speech_sec: float = 0.0
    rms: float = 0.0
    peak: float = 0.0
    snr_db: float = 0.0
    clipping_ratio: float = 0.0
    clean_wav_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "quality_level": self.quality_level,
            "message_ar": self.message_ar,
            "warnings_ar": self.warnings_ar,
            "duration_sec": round(self.duration_sec, 2),
            "active_speech_sec": round(self.active_speech_sec, 2),
            "rms": round(self.rms, 4),
            "peak": round(self.peak, 4),
            "snr_db": round(self.snr_db, 1),
            "clipping_ratio": round(self.clipping_ratio, 4),
            "recommended_min_sec": TTS_RECOMMENDED_MIN_SEC,
            "recommended_max_sec": TTS_RECOMMENDED_MAX_SEC,
        }


def convert_audio_to_wav(input_path: Path, output_wav_path: Path, sample_rate: int = 24000) -> None:
    """Decode any audio format (webm/mp3/m4a/ogg/wav) to mono PCM WAV via ffmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        str(output_wav_path),
    ]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0 or not output_wav_path.exists():
        raise RuntimeError(f"FFmpeg decode failed: {proc.stderr[-400:]}")


def validate_and_prepare_audio(input_path: Path, clean_wav_path: Path) -> AudioValidationResult:
    """Validate audio recording quality, detect silence/noise, and save clean WAV."""
    try:
        convert_audio_to_wav(input_path, clean_wav_path, sample_rate=24000)
        samples, sr = sf.read(str(clean_wav_path), dtype="float32")
    except Exception as exc:
        return AudioValidationResult(
            valid=False,
            quality_level="error",
            message_ar=f"تعذّر قراءة ملف الصوت أو فك ترميزه. يرجى تجربة ملف WAV أو MP3 أو التسجيل من الميكروفون. ({exc})",
            warnings_ar=[],
        )

    if samples.ndim > 1:
        samples = np.mean(samples, axis=1)

    if samples.size == 0 or sr <= 0:
        return AudioValidationResult(
            valid=False,
            quality_level="error",
            message_ar="ملف الصوت فارغ ولا يحتوي على أي بيانات.",
            warnings_ar=[],
        )

    duration_sec = float(samples.size) / float(sr)
    abs_samples = np.abs(samples)
    peak = float(np.max(abs_samples))
    rms = float(np.sqrt(np.mean(samples ** 2)))
    clipping_ratio = float(np.mean(abs_samples >= 0.99))

    # Frame-level RMS (20 ms frames) for speech activity & SNR estimation
    frame_len = max(1, int(0.02 * sr))
    n_frames = samples.size // frame_len
    if n_frames > 0:
        frames = samples[: n_frames * frame_len].reshape(n_frames, frame_len)
        frame_rms = np.sqrt(np.mean(frames ** 2, axis=1))
        noise_floor = float(np.percentile(frame_rms, 15))
        speech_level = float(np.percentile(frame_rms, 90))
        snr_db = float(20.0 * np.log10((speech_level + 1e-7) / (noise_floor + 1e-7)))
        active_thresh = max(AUDIO_SILENT_RMS_THRESHOLD, noise_floor * 2.2)
        active_speech_sec = float(np.sum(frame_rms >= active_thresh)) * 0.02
    else:
        snr_db = 0.0
        active_speech_sec = 0.0

    # Reject completely silent or way-too-short recordings
    if rms < AUDIO_SILENT_RMS_THRESHOLD or peak < 0.015 or active_speech_sec < AUDIO_MIN_ACTIVE_SPEECH_SEC:
        return AudioValidationResult(
            valid=False,
            quality_level="error",
            message_ar="التسجيل الصوتي صامت أو منخفض جدًا ولا يحتوي على كلام واضح. يرجى إعادة التسجيل أو رفع عينة بصوت واضح.",
            warnings_ar=[],
            duration_sec=duration_sec,
            active_speech_sec=active_speech_sec,
            rms=rms,
            peak=peak,
            snr_db=snr_db,
            clipping_ratio=clipping_ratio,
        )

    if duration_sec < AUDIO_MIN_VALID_SEC:
        return AudioValidationResult(
            valid=False,
            quality_level="error",
            message_ar=(
                f"مدة العينة الصوتية ({duration_sec:.1f} ثانية) قصيرة جدًا. "
                f"الحد الأدنى {AUDIO_MIN_VALID_SEC:.1f} ثوانٍ، ويُنصح بـ {int(TTS_RECOMMENDED_MIN_SEC)}–{int(TTS_RECOMMENDED_MAX_SEC)} ثوانٍ."
            ),
            warnings_ar=[],
            duration_sec=duration_sec,
            active_speech_sec=active_speech_sec,
            rms=rms,
            peak=peak,
            snr_db=snr_db,
            clipping_ratio=clipping_ratio,
        )

    warnings: list[str] = []
    if duration_sec < TTS_RECOMMENDED_MIN_SEC:
        warnings.append(
            f"العينة قصيرة نسبيًا ({duration_sec:.1f} ث). يُفضّل {int(TTS_RECOMMENDED_MIN_SEC)}–{int(TTS_RECOMMENDED_MAX_SEC)} ثوانٍ لاستخلاص بصمة الصوت بدقة أعلى."
        )
    elif duration_sec > 20.0:
        warnings.append(
            f"مدة العينة ({duration_sec:.1f} ث) طويلة؛ سيستخدم النموذج أول 6–10 ثوانٍ من الكلام لاستخلاص نبرة المتحدث."
        )

    if rms < AUDIO_LOW_RMS_THRESHOLD:
        warnings.append("مستوى الصوت منخفض قليلًا (قد تنخفض جودة الاستنساخ). يُفضّل التحدث قرب الميكروفون.")

    if clipping_ratio > AUDIO_CLIPPING_RATIO_THRESHOLD:
        warnings.append("يوجد تشويه/تشبّع صوتي (Clipping) في التسجيل؛ قد يؤثر ذلك على نقاء الصوت المولّد.")

    if snr_db < AUDIO_MIN_SNR_DB:
        warnings.append("التسجيل منخفض الجودة أو يحتوي على ضوضاء خلفية ملحوظة. يُنصح بتسجيل عينة في مكان أهدأ.")

    # Trim long leading/trailing silence (>0.4s) & peak-normalize softly to -1 dBFS for clean cloning
    non_silent = np.where(abs_samples > max(0.008, rms * 0.25))[0]
    if non_silent.size > 0:
        pad = int(0.25 * sr)
        start_idx = max(0, int(non_silent[0]) - pad)
        end_idx = min(samples.size, int(non_silent[-1]) + pad)
        trimmed = samples[start_idx:end_idx]
        if trimmed.size >= int(AUDIO_MIN_VALID_SEC * sr):
            samples = trimmed

    max_val = float(np.max(np.abs(samples)))
    if 0.01 < max_val < 0.7 or max_val > 0.95:
        samples = samples * (0.89 / max_val)

    sf.write(str(clean_wav_path), samples, sr, subtype="PCM_16")

    quality_level = "warning" if warnings else "good"
    message_ar = (
        f"تم قبول العينة الصوتية ({duration_sec:.1f} ثانية)."
        if not warnings
        else f"تم قبول العينة ({duration_sec:.1f} ثانية) مع ملاحظات لتحسين الجودة."
    )

    return AudioValidationResult(
        valid=True,
        quality_level=quality_level,
        message_ar=message_ar,
        warnings_ar=warnings,
        duration_sec=duration_sec,
        active_speech_sec=active_speech_sec,
        rms=rms,
        peak=peak,
        snr_db=snr_db,
        clipping_ratio=clipping_ratio,
        clean_wav_path=str(clean_wav_path),
    )
