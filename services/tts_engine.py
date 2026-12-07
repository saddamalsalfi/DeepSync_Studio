"""Multilingual zero-shot voice cloning TTS engine powered by Chatterbox Multilingual."""

from __future__ import annotations

import contextlib
import io
import os
import sys
import threading
from pathlib import Path
from typing import Any

# Ensure HF downloads don't hang on Windows Xet bridge
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import librosa
import numpy as np
import soundfile as sf
import torch

from config import (
    CHATTERBOX_MODEL_DIR,
    CHATTERBOX_REQUIRED_FILES,
    LANGUAGE_ARABIC_NAMES,
    PRIMARY_LANGUAGES,
    TTS_RECOMMENDED_MAX_SEC,
    TTS_RECOMMENDED_MIN_SEC,
)


def _select_torch_device() -> str:
    """Select CUDA only when a compatible >=5.5 GB GPU is present; otherwise use CPU."""
    forced = os.getenv("TALKFACE_DEVICE", "").strip().lower()
    if forced in ("cpu", "cuda"):
        if forced == "cuda" and not torch.cuda.is_available():
            return "cpu"
        return forced

    if torch.cuda.is_available():
        try:
            props = torch.cuda.get_device_properties(0)
            vram_gb = props.total_memory / (1024 ** 3)
            major, _minor = props.major, props.minor
            # Prebuilt PyTorch 2.6+ CUDA kernels target >= SM 6.0/7.0 and Chatterbox needs ~5GB+ VRAM
            if major >= 6 and vram_gb >= 5.5:
                return "cuda"
        except Exception:
            pass
    return "cpu"


class MultilingualTTSEngine:
    """Thread-safe lazy singleton wrapper around ChatterboxMultilingualTTS."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._device = _select_torch_device()
        self._supported_languages_cache: dict[str, str] | None = None

    @property
    def device(self) -> str:
        return self._device

    def get_supported_languages(self) -> dict[str, str]:
        if self._supported_languages_cache is None:
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            self._supported_languages_cache = ChatterboxMultilingualTTS.get_supported_languages()
        return self._supported_languages_cache

    def get_capabilities(self) -> dict[str, Any]:
        supported = self.get_supported_languages()
        additional = []
        for code, en_name in supported.items():
            if code in PRIMARY_LANGUAGES:
                continue
            additional.append(
                {
                    "code": code,
                    "name_en": en_name,
                    "name_ar": LANGUAGE_ARABIC_NAMES.get(code, en_name),
                }
            )
        return {
            "model_name": "Chatterbox Multilingual TTS (Resemble AI)",
            "device": self._device,
            "primary_languages": list(PRIMARY_LANGUAGES.values()),
            "additional_languages": additional,
            "total_supported_languages": len(supported),
            "recommended_sample_min_sec": TTS_RECOMMENDED_MIN_SEC,
            "recommended_sample_max_sec": TTS_RECOMMENDED_MAX_SEC,
        }

    def ensure_loaded(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            import perth

            if getattr(perth, "PerthImplicitWatermarker", None) is None:
                perth.PerthImplicitWatermarker = perth.DummyWatermarker

            from chatterbox.mtl_tts import REPO_ID, ChatterboxMultilingualTTS

            CHATTERBOX_MODEL_DIR.mkdir(parents=True, exist_ok=True)
            missing = [f for f in CHATTERBOX_REQUIRED_FILES if not (CHATTERBOX_MODEL_DIR / f).exists()]
            if missing:
                from huggingface_hub import snapshot_download

                snapshot_download(
                    repo_id=REPO_ID,
                    repo_type="model",
                    revision="main",
                    allow_patterns=list(CHATTERBOX_REQUIRED_FILES),
                    local_dir=str(CHATTERBOX_MODEL_DIR),
                    token=os.getenv("HF_TOKEN"),
                )

            self._model = ChatterboxMultilingualTTS.from_local(CHATTERBOX_MODEL_DIR, self._device)

    def synthesize(
        self,
        text: str,
        language_id: str,
        reference_wav_path: Path,
        output_wav_24k_path: Path,
        output_wav_16k_path: Path,
        cross_lingual: bool = False,
    ) -> float:
        """
        Synthesize speech in `language_id` cloning the voice in `reference_wav_path`.
        Returns the duration of the generated audio in seconds.
        """
        self.ensure_loaded()
        assert self._model is not None

        lang = language_id.lower().strip()
        supported = self.get_supported_languages()
        if lang not in supported:
            raise ValueError(f"اللغة '{language_id}' غير مدعومة في نموذج الصوت.")

        # Slightly lower cfg_weight for cross-lingual speech so target-language accent stays natural
        cfg_weight = 0.38 if cross_lingual else 0.50

        with self._lock:
            # Guard against Windows OSError(22, 'Invalid argument') from tqdm/print when stderr is not a console
            err_stream = sys.stderr
            try:
                if err_stream is None:
                    raise OSError(22, "Invalid stream")
                err_stream.flush()
                redirect_ctx = contextlib.nullcontext()
            except OSError:
                redirect_ctx = contextlib.redirect_stderr(io.StringIO())

            with redirect_ctx:
                wav_tensor = self._model.generate(
                    text=text,
                    language_id=lang,
                    audio_prompt_path=str(reference_wav_path),
                    exaggeration=0.50,
                    cfg_weight=cfg_weight,
                    temperature=0.75,
                    repetition_penalty=2.0,
                )
            sr = int(self._model.sr)

        audio = wav_tensor.squeeze().detach().cpu().numpy().astype(np.float32)
        if audio.ndim > 1:
            audio = np.mean(audio, axis=0)

        # Trim excessive leading/trailing dead air while preserving natural 120ms start/180ms end pauses
        abs_a = np.abs(audio)
        thresh = max(0.004, float(np.max(abs_a)) * 0.015) if abs_a.size else 0.004
        nz = np.where(abs_a > thresh)[0]
        if nz.size > 0:
            s_idx = max(0, int(nz[0]) - int(0.10 * sr))
            e_idx = min(audio.size, int(nz[-1]) + int(0.18 * sr))
            audio = audio[s_idx:e_idx]

        # Normalize peak cleanly
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 1e-5:
            audio = audio * (0.89 / peak)

        sf.write(str(output_wav_24k_path), audio, sr, subtype="PCM_16")
        audio_16k = librosa.resample(audio, orig_sr=sr, target_sr=16000)
        sf.write(str(output_wav_16k_path), audio_16k, 16000, subtype="PCM_16")

        return float(audio.size) / float(sr)


tts_engine = MultilingualTTSEngine()
