"""Numerical reference checks for the Wav2Lip audio preprocessing pipeline."""

import numpy as np

from services.lipsync_engine import (
    _compute_frame_rms,
    _compute_speech_activity_gates,
    _compute_wav2lip_mel,
)


def test_wav2lip_audio_preprocessing_reference() -> None:
    time = np.arange(16000, dtype=np.float32) / 16000
    wave = (0.2 * np.sin(2 * np.pi * 220 * time)).astype(np.float32)

    mel = _compute_wav2lip_mel(wave)
    rms = _compute_frame_rms(wave, 25, 25.0)
    gates = _compute_speech_activity_gates(rms)

    assert mel.shape == (80, 81)
    assert mel.dtype == rms.dtype == gates.dtype == np.float32
    np.testing.assert_allclose(
        mel[[0, 3, 4, 5, 79], [0, 40, 40, 40, 80]],
        [-1.0839968, 0.7238391, 0.8256645, -1.0133179, -3.0155087],
        rtol=0,
        atol=5e-4,
    )
    np.testing.assert_allclose(
        rms[:5], [0.14142135, 0.14203322, 0.1406102, 0.14211519, 0.14110443], rtol=0, atol=1e-5
    )
    np.testing.assert_array_equal(gates, np.ones(25, dtype=np.float32))
    np.testing.assert_array_equal(
        _compute_speech_activity_gates(np.zeros(25, dtype=np.float32)),
        np.zeros(25, dtype=np.float32),
    )
