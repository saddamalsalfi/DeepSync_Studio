"""ONNX Wav2Lip lip-sync engine with canonical affine alignment, natural blinks, speech-coupled motion, and watermark."""

from __future__ import annotations

import math
import os
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import arabic_reshaper
import cv2
import imageio_ffmpeg
import librosa
import numpy as np
import onnxruntime as ort
import soundfile as sf
from bidi.algorithm import get_display
from huggingface_hub import hf_hub_download
from PIL import Image, ImageDraw, ImageFont
from scipy import signal

from config import (
    MODELS_CACHE_DIR,
    TARGET_FPS,
    WAV2LIP_FILENAME,
    WAV2LIP_HF_REPO,
    WAV2LIP_MODEL_PATH,
)
from services.face_validator import FaceValidationResult, load_oriented_rgb_image

# Wav2Lip standard mel-spectrogram hyperparameters (16 kHz)
_SR = 16000
_N_FFT = 800
_HOP_SIZE = 200
_WIN_SIZE = 800
_NUM_MELS = 80
_FMIN = 55
_FMAX = 7600
_PREEMPHASIS = 0.97
_REF_LEVEL_DB = 20.0
_MIN_LEVEL_DB = -100.0
_MAX_ABS_VALUE = 4.0
_MEL_STEP_SIZE = 16

_MEL_BASIS = librosa.filters.mel(sr=_SR, n_fft=_N_FFT, n_mels=_NUM_MELS, fmin=_FMIN, fmax=_FMAX)


def _compute_wav2lip_mel(wav_16k: np.ndarray) -> np.ndarray:
    """Compute Wav2Lip-compatible 80-band symmetric normalized mel spectrogram (80 x T)."""
    pre = signal.lfilter([1.0, -_PREEMPHASIS], [1.0], wav_16k.astype(np.float32))
    stft = librosa.stft(y=pre, n_fft=_N_FFT, hop_length=_HOP_SIZE, win_length=_WIN_SIZE)
    mel_spec = np.dot(_MEL_BASIS, np.abs(stft))
    mel_db = 20.0 * np.log10(np.maximum(1e-5, mel_spec)) - _REF_LEVEL_DB
    norm = (2.0 * _MAX_ABS_VALUE) * ((mel_db - _MIN_LEVEL_DB) / (-_MIN_LEVEL_DB)) - _MAX_ABS_VALUE
    return np.clip(norm, -_MAX_ABS_VALUE, _MAX_ABS_VALUE).astype(np.float32)


def _compute_frame_rms(wav_16k: np.ndarray, num_frames: int, fps: float) -> np.ndarray:
    half_win = int(0.030 * _SR)
    rms_vals = np.zeros(num_frames, dtype=np.float32)
    n_samples = wav_16k.shape[0]
    for i in range(num_frames):
        center = int(round((i + 0.5) * _SR / fps))
        s = max(0, center - half_win)
        e = min(n_samples, center + half_win)
        if e > s:
            seg = wav_16k[s:e]
            rms_vals[i] = float(np.sqrt(np.mean(seg * seg)))
    return rms_vals


def _compute_speech_activity_gates(rms_vals: np.ndarray) -> np.ndarray:
    """
    Hysteresis speech-activity gate in [0, 1].
    Holds 1.0 across active syllables/consonants for crisp full articulation,
    and smoothly closes to 0.0 during genuine pauses (>120 ms silence).
    """
    num_frames = len(rms_vals)
    if num_frames == 0 or np.max(rms_vals) < 1e-5:
        return np.zeros(num_frames, dtype=np.float32)

    active_ref = float(np.percentile(rms_vals, 90))
    onset_thresh = max(0.010, active_ref * 0.12)
    sustain_thresh = max(0.006, active_ref * 0.06)

    raw_active = np.zeros(num_frames, dtype=np.float32)
    in_speech = False
    hangover = 0
    max_hangover = 3  # ~120 ms bridge across short plosive/consonant dips

    for i in range(num_frames):
        r = float(rms_vals[i])
        if r >= onset_thresh:
            in_speech = True
            hangover = max_hangover
        elif in_speech and r >= sustain_thresh:
            hangover = max_hangover
        elif hangover > 0:
            hangover -= 1
        else:
            in_speech = False
        raw_active[i] = 1.0 if in_speech else 0.0

    # Smooth attack (1-2 frames) and release (3 frames)
    gates = raw_active.copy()
    for i in range(1, num_frames):
        alpha = 0.72 if raw_active[i] > gates[i - 1] else 0.35
        gates[i] = alpha * raw_active[i] + (1.0 - alpha) * gates[i - 1]
    return np.clip(gates, 0.0, 1.0)


def _compute_blink_schedule(num_frames: int, fps: float, gates: np.ndarray) -> np.ndarray:
    """Generate natural periodic blink weights in [0, 1] (~200 ms per blink every ~3.4 s)."""
    blinks = np.zeros(num_frames, dtype=np.float32)
    if num_frames < int(fps * 1.4):
        return blinks

    interval = int(round(3.4 * fps))
    next_blink = int(round(1.6 * fps))
    shape = np.array([0.35, 0.85, 1.0, 0.75, 0.28], dtype=np.float32)

    while next_blink + len(shape) < num_frames - 4:
        # Prefer placing blink near a pause if one occurs within ±10 frames
        best_idx = next_blink
        window_start = max(8, next_blink - 10)
        window_end = min(num_frames - len(shape) - 4, next_blink + 10)
        if window_end > window_start:
            local_min = window_start + int(np.argmin(gates[window_start:window_end]))
            if gates[local_min] < 0.3:
                best_idx = local_min

        for k, val in enumerate(shape):
            blinks[best_idx + k] = max(blinks[best_idx + k], float(val))
        next_blink = best_idx + interval

    return blinks


def _apply_eye_blink(
    frame_bgr: np.ndarray,
    upper_lid: list[tuple[float, float]],
    lower_lid: list[tuple[float, float]],
    blink_amount: float,
) -> None:
    """Render natural upper-eyelid closure in-place onto `frame_bgr`."""
    if blink_amount <= 0.03 or len(upper_lid) < 4 or len(lower_lid) < 4:
        return

    up_arr = np.array(upper_lid, dtype=np.float32)
    lo_arr = np.array(lower_lid, dtype=np.float32)

    all_pts = np.vstack([up_arr, lo_arr])
    ex1 = float(np.min(all_pts[:, 0]))
    ey1 = float(np.min(all_pts[:, 1]))
    ex2 = float(np.max(all_pts[:, 0]))
    ey2 = float(np.max(all_pts[:, 1]))

    ew = max(8.0, ex2 - ex1)
    eh = max(4.0, ey2 - ey1)
    pad_x = max(5, int(round(ew * 0.22)))
    pad_top = max(6, int(round(eh * 0.85)))
    pad_bot = max(4, int(round(eh * 0.35)))

    img_h, img_w = frame_bgr.shape[:2]
    rx1 = max(0, int(math.floor(ex1 - pad_x)))
    ry1 = max(0, int(math.floor(ey1 - pad_top)))
    rx2 = min(img_w, int(math.ceil(ex2 + pad_x)))
    ry2 = min(img_h, int(math.ceil(ey2 + pad_bot)))

    roi_w = rx2 - rx1
    roi_h = ry2 - ry1
    if roi_w < 10 or roi_h < 8:
        return

    roi = frame_bgr[ry1:ry2, rx1:rx2]
    xs = np.arange(roi_w, dtype=np.float32) + rx1
    ys = np.arange(roi_h, dtype=np.float32) + ry1
    grid_x, grid_y = np.meshgrid(xs, ys)

    # Sort upper and lower lid points left-to-right to interpolate y_upper(x) and y_lower(x)
    up_sorted = up_arr[np.argsort(up_arr[:, 0])]
    lo_sorted = lo_arr[np.argsort(lo_arr[:, 0])]
    y_up_x = np.interp(xs, up_sorted[:, 0], up_sorted[:, 1])
    y_lo_x = np.interp(xs, lo_sorted[:, 0], lo_sorted[:, 1])

    gap_x = np.maximum(0.0, y_lo_x - y_up_x)
    # Horizontal taper to zero at eye corners
    cx_eye = 0.5 * (ex1 + ex2)
    half_ew = max(4.0, 0.5 * ew)
    x_weight = np.clip(1.0 - ((xs - cx_eye) / (half_ew * 1.05)) ** 2, 0.0, 1.0)

    # Displace upper eyelid skin smoothly downward to close the gap
    disp_y = np.zeros((roi_h, roi_w), dtype=np.float32)
    for col in range(roi_w):
        if x_weight[col] <= 0.01 or gap_x[col] <= 0.5:
            continue
        target_close_y = y_lo_x[col] - 0.12 * gap_x[col]
        # Vertical influence from above upper lid down to lower lid
        y_col = grid_y[:, col]
        top_influence = y_up_x[col] - max(4.0, eh * 0.75)
        vert_w = np.zeros(roi_h, dtype=np.float32)
        in_band = (y_col >= top_influence) & (y_col <= target_close_y)
        if np.any(in_band):
            norm_t = (y_col[in_band] - top_influence) / max(1.0, target_close_y - top_influence)
            vert_w[in_band] = np.sin(0.5 * math.pi * norm_t) ** 0.85
        disp_y[:, col] = blink_amount * gap_x[col] * 0.92 * x_weight[col] * vert_w

    map_x = (grid_x - rx1).astype(np.float32)
    map_y = np.clip((grid_y - ry1) - disp_y, 0.0, roi_h - 1.0).astype(np.float32)
    warped = cv2.remap(roi, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    # Subtle lash-line darkening at maximum blink for realism
    if blink_amount > 0.55:
        lash_alpha = 0.25 * ((blink_amount - 0.55) / 0.45)
        for col in range(roi_w):
            if x_weight[col] > 0.15:
                ly = int(round(y_lo_x[col] - ry1))
                if 1 <= ly < roi_h - 1:
                    warped[ly, col] = np.clip(warped[ly, col].astype(np.float32) * (1.0 - lash_alpha * x_weight[col]), 0, 255).astype(np.uint8)

    frame_bgr[ry1:ry2, rx1:rx2] = warped


def _compute_motion_trajectory(
    rms_vals: np.ndarray,
    gates: np.ndarray,
    num_frames: int,
    fps: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute smooth speech-coupled head/studio motion trajectories:
    (dx_px, dy_px, angle_deg, scale_factor).
    """
    t = np.arange(num_frames, dtype=np.float32) / float(fps)

    # Smooth RMS energy into gentle emphasis curve (~1.5 Hz)
    if num_frames > 5:
        kernel = np.hanning(11).astype(np.float32)
        kernel /= np.sum(kernel)
        smooth_rms = np.convolve(rms_vals, kernel, mode="same")
        ref = max(1e-4, float(np.percentile(smooth_rms, 90)))
        emphasis = np.clip(smooth_rms / ref, 0.0, 1.3) * gates
    else:
        emphasis = np.zeros(num_frames, dtype=np.float32)

    # Gentle natural breathing + speech-coupled micro-nods & sway (always bounded & smooth)
    dx = 1.6 * np.sin(2.0 * math.pi * 0.19 * t) + 0.9 * emphasis * np.sin(2.0 * math.pi * 0.72 * t)
    dy = -2.4 * emphasis + 1.2 * np.sin(2.0 * math.pi * 0.26 * t)
    angle = 0.45 * np.sin(2.0 * math.pi * 0.17 * t) + 0.35 * emphasis * np.sin(2.0 * math.pi * 0.65 * t)
    # 2.2% overscan base so edges never reveal black borders
    scale = 1.022 + 0.004 * np.sin(2.0 * math.pi * 0.23 * t) + 0.004 * emphasis

    return dx, dy, angle, scale


def _find_arabic_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _create_watermark_overlay(width: int, height: int) -> tuple[np.ndarray, np.ndarray]:
    """
    Create a pre-rendered small corner watermark badge ("مولّد بالذكاء الاصطناعي • AI Generated")
    returning (badge_rgb_float, alpha_float_hw1).
    """
    font_size = max(12, min(19, int(round(height * 0.021))))
    font = _find_arabic_font(font_size)

    raw_label = "مولّد بالذكاء الاصطناعي  •  AI Generated"
    reshaped = arabic_reshaper.reshape(raw_label)
    bidi_label = get_display(reshaped)

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    bbox = draw.textbbox((0, 0), bidi_label, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    pad_x = max(10, int(font_size * 0.7))
    pad_y = max(5, int(font_size * 0.38))
    margin = max(12, int(min(width, height) * 0.022))

    box_w = tw + pad_x * 2
    box_h = th + pad_y * 2
    x1 = margin
    y1 = height - margin - box_h
    x2 = x1 + box_w
    y2 = y1 + box_h

    radius = max(6, box_h // 3)
    draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        fill=(15, 23, 42, 165),
        outline=(255, 255, 255, 70),
        width=1,
    )
    text_x = x1 + pad_x - bbox[0]
    text_y = y1 + pad_y - bbox[1]
    draw.text((text_x, text_y), bidi_label, font=font, fill=(248, 250, 252, 235))

    arr = np.array(overlay, dtype=np.uint8)
    rgb = arr[:, :, :3].astype(np.float32)
    alpha = (arr[:, :, 3:4].astype(np.float32)) / 255.0
    return rgb, alpha


def _compute_canonical_wav2lip_matrix(face_info: FaceValidationResult, patch_size: int = 256) -> np.ndarray | None:
    """
    Compute 2x3 affine matrix mapping portrait coordinates into a canonical upright
    `patch_size x patch_size` Wav2Lip face patch where:
      - eye midpoint sits at (0.50, 0.28)
      - mouth center sits at (0.50, 0.67)
      - eyes are perfectly horizontal
    """
    if face_info.eye_left is None or face_info.eye_right is None or face_info.mouth_center is None:
        return None

    le = np.array(face_info.eye_left, dtype=np.float32)
    re = np.array(face_info.eye_right, dtype=np.float32)
    mc = np.array(face_info.mouth_center, dtype=np.float32)

    eye_mid = 0.5 * (le + re)
    eye_vec = re - le
    roll_rad = math.atan2(float(eye_vec[1]), max(float(eye_vec[0]), 1e-5))

    # Measure vertical eye-to-mouth distance along the upright face axis
    sin_r, cos_r = math.sin(-roll_rad), math.cos(-roll_rad)
    rel_mc = mc - eye_mid
    mouth_dy_upright = rel_mc[0] * sin_r + rel_mc[1] * cos_r
    if mouth_dy_upright < 15.0:
        return None

    target_eye_y = 0.28 * patch_size
    target_mouth_y = 0.67 * patch_size
    scale = (target_mouth_y - target_eye_y) / mouth_dy_upright

    cos_s = scale * cos_r
    sin_s = scale * sin_r
    dest_x = 0.50 * patch_size
    dest_y = target_eye_y
    tx = dest_x - (cos_s * float(eye_mid[0]) - sin_s * float(eye_mid[1]))
    ty = dest_y - (sin_s * float(eye_mid[0]) + cos_s * float(eye_mid[1]))
    return np.array([[cos_s, -sin_s, tx], [sin_s, cos_s, ty]], dtype=np.float32)


def _build_canonical_mouth_mask(patch_size: int = 256) -> np.ndarray:
    """Build smooth [0, 1] mask in canonical patch coordinates covering mouth + chin only."""
    mask = np.zeros((patch_size, patch_size), dtype=np.float32)
    # In canonical patch: mouth center is at (0.50, 0.67), nose tip ~0.49, chin ~0.89
    poly = np.array(
        [
            [0.50, 0.54],
            [0.68, 0.57],
            [0.74, 0.69],
            [0.67, 0.87],
            [0.50, 0.92],
            [0.33, 0.87],
            [0.26, 0.69],
            [0.32, 0.57],
        ],
        dtype=np.float32,
    )
    poly_px = np.round(poly * patch_size).astype(np.int32)
    cv2.fillPoly(mask, [poly_px], 1.0)
    k = max(13, (patch_size // 11) | 1)
    mask = cv2.GaussianBlur(mask, (k, k), 0)
    return np.clip(mask, 0.0, 1.0)[:, :, None]


def _color_match_patch(pred_bgr: np.ndarray, ref_bgr: np.ndarray, mask_hw1: np.ndarray) -> np.ndarray:
    """Match subtle skin luminance/color statistics in the mask transition zone."""
    border = (mask_hw1[:, :, 0] > 0.06) & (mask_hw1[:, :, 0] < 0.72)
    if np.sum(border) < 40:
        return pred_bgr

    out = pred_bgr.astype(np.float32)
    ref_f = ref_bgr.astype(np.float32)
    for c in range(3):
        ref_mean = float(np.mean(ref_f[:, :, c][border]))
        pred_mean = float(np.mean(out[:, :, c][border]))
        shift = np.clip(ref_mean - pred_mean, -14.0, 14.0)
        out[:, :, c] = np.clip(out[:, :, c] + shift, 0.0, 255.0)
    return out


class JobCancelledError(RuntimeError):
    """Raised internally when a generation job is cancelled mid-render."""


class Wav2LipOnnxEngine:
    """Thread-safe lazy singleton wrapper for ONNX Wav2Lip-GAN lip synchronization."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._session: ort.InferenceSession | None = None

    def ensure_loaded(self) -> None:
        if self._session is not None:
            return
        with self._lock:
            if self._session is not None:
                return
            MODELS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
            if not WAV2LIP_MODEL_PATH.exists() or WAV2LIP_MODEL_PATH.stat().st_size < 10_000_000:
                hf_hub_download(
                    repo_id=WAV2LIP_HF_REPO,
                    filename=WAV2LIP_FILENAME,
                    local_dir=str(MODELS_CACHE_DIR),
                )
            opts = ort.SessionOptions()
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            providers = ["CPUExecutionProvider"]
            available = ort.get_available_providers()
            if "DmlExecutionProvider" in available and os.getenv("TALKFACE_USE_DML", "0") == "1":
                providers = ["DmlExecutionProvider", "CPUExecutionProvider"]
            self._session = ort.InferenceSession(
                str(WAV2LIP_MODEL_PATH),
                sess_options=opts,
                providers=providers,
            )

    def render_talking_video(
        self,
        image_path: Path,
        face_info: FaceValidationResult,
        audio_24k_path: Path,
        audio_16k_path: Path,
        output_mp4_path: Path,
        temp_silent_mp4_path: Path,
        natural_motion: bool = True,
        progress_cb: Callable[[int, str], None] | None = None,
        cancel_event: threading.Event | None = None,
    ) -> float:
        """
        Animate the portrait (`image_path`) in sync with `audio_16k_path`, mux `audio_24k_path`,
        add natural blinks & optional speech-coupled head motion + AI watermark,
        and export to `output_mp4_path`. Returns duration in seconds.
        """
        self.ensure_loaded()
        assert self._session is not None

        if face_info.wav2lip_crop is None:
            raise ValueError("بيانات منطقة الوجه غير متوفرة لمزامنة الشفاه.")

        base_rgb = load_oriented_rgb_image(image_path, max_dim=1600)
        img_h, img_w = base_rgb.shape[:2]

        out_w = img_w - (img_w % 2)
        out_h = img_h - (img_h % 2)
        if out_w != img_w or out_h != img_h:
            base_rgb = base_rgb[:out_h, :out_w]

        base_bgr = cv2.cvtColor(base_rgb, cv2.COLOR_RGB2BGR)

        wav_16k, _ = sf.read(str(audio_16k_path), dtype="float32")
        if wav_16k.ndim > 1:
            wav_16k = np.mean(wav_16k, axis=1)

        info_24k = sf.info(str(audio_24k_path))
        audio_duration = float(info_24k.frames) / float(info_24k.samplerate)
        fps = TARGET_FPS
        num_frames = max(1, int(np.ceil(audio_duration * fps)))

        mel = _compute_wav2lip_mel(wav_16k)
        mel_step_multiplier = 80.0 / fps

        mel_chunks = []
        for i in range(num_frames):
            start_idx = int(round(i * mel_step_multiplier))
            if start_idx + _MEL_STEP_SIZE <= mel.shape[1]:
                chunk = mel[:, start_idx : start_idx + _MEL_STEP_SIZE]
            else:
                chunk = mel[:, -_MEL_STEP_SIZE:]
                if chunk.shape[1] < _MEL_STEP_SIZE:
                    pad_n = _MEL_STEP_SIZE - chunk.shape[1]
                    chunk = np.pad(chunk, ((0, 0), (0, pad_n)), mode="edge")
            mel_chunks.append(chunk)

        rms_vals = _compute_frame_rms(wav_16k, num_frames, fps)
        gates = _compute_speech_activity_gates(rms_vals)
        blinks = _compute_blink_schedule(num_frames, fps, gates) if natural_motion else np.zeros(num_frames, dtype=np.float32)
        dx_traj, dy_traj, ang_traj, scl_traj = _compute_motion_trajectory(rms_vals, gates, num_frames, fps)

        # Canonical affine-aligned Wav2Lip patch (256x256 -> 96x96)
        patch_size = 256
        M_canon = _compute_canonical_wav2lip_matrix(face_info, patch_size=patch_size)
        if M_canon is not None:
            M_inv = cv2.invertAffineTransform(M_canon)
            ref_patch_bgr = cv2.warpAffine(
                base_bgr, M_canon, (patch_size, patch_size), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
            )
            canon_mask = _build_canonical_mouth_mask(patch_size=patch_size)
            # Precompute full-frame feathered inverse mask once
            full_mask_hw1 = cv2.warpAffine(
                canon_mask[:, :, 0], M_inv, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0
            )[:, :, None]
            face_96 = cv2.resize(ref_patch_bgr, (96, 96), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        else:
            # Axis-aligned fallback
            wx1, wy1, wx2, wy2 = face_info.wav2lip_crop
            wx2 = min(out_w, wx2)
            wy2 = min(out_h, wy2)
            ref_patch_bgr = base_bgr[wy1:wy2, wx1:wx2]
            face_96 = cv2.resize(ref_patch_bgr, (96, 96), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            canon_mask = _build_canonical_mouth_mask(patch_size=96)
            M_inv = None

        face_masked = face_96.copy()
        face_masked[48:, :, :] = 0.0
        vid_single = np.concatenate((face_masked, face_96), axis=2)
        vid_single = np.transpose(vid_single, (2, 0, 1))[None, ...].astype(np.float32)

        wm_rgb, wm_alpha = _create_watermark_overlay(out_w, out_h)
        wm_bgr = wm_rgb[:, :, ::-1]

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        encode_cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{out_w}x{out_h}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-i",
            str(audio_24k_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{audio_duration:.4f}",
            "-movflags",
            "+faststart",
            str(output_mp4_path),
        ]

        proc = subprocess.Popen(
            encode_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        batch_size = 16
        base_bgr_f = base_bgr.astype(np.float32)
        ref_patch_f = ref_patch_bgr.astype(np.float32)
        prev_pred_patch: np.ndarray | None = None

        # Precompute ROI slice when canonical matrix is active to avoid blending whole 1280px image
        if M_inv is not None:
            nz_y, nz_x = np.where(full_mask_hw1[:, :, 0] > 0.005)
            roi_y1, roi_y2 = int(np.min(nz_y)), int(np.max(nz_y)) + 1
            roi_x1, roi_x2 = int(np.min(nz_x)), int(np.max(nz_x)) + 1
            roi_mask = full_mask_hw1[roi_y1:roi_y2, roi_x1:roi_x2]
            roi_base_f = base_bgr_f[roi_y1:roi_y2, roi_x1:roi_x2]

        try:
            for start in range(0, num_frames, batch_size):
                end = min(num_frames, start + batch_size)
                cur_b = end - start

                mel_batch = np.stack(mel_chunks[start:end], axis=0)[:, None, :, :].astype(np.float32)
                vid_batch = np.repeat(vid_single, cur_b, axis=0)

                pred_batch = self._session.run(["gen"], {"mel": mel_batch, "vid": vid_batch})[0]

                for j in range(cur_b):
                    frame_idx = start + j
                    if cancel_event is not None and cancel_event.is_set():
                        raise JobCancelledError("تم إلغاء مهمة التوليد.")
                    gate = float(gates[frame_idx])

                    pred_bgr_96 = np.transpose(np.clip(pred_batch[j], 0.0, 1.0) * 255.0, (1, 2, 0)).astype(np.uint8)

                    if M_inv is not None:
                        pred_patch = cv2.resize(
                            pred_bgr_96, (patch_size, patch_size), interpolation=cv2.INTER_LANCZOS4
                        ).astype(np.float32)
                        blurred = cv2.GaussianBlur(pred_patch, (0, 0), 1.1)
                        pred_patch = np.clip(1.22 * pred_patch - 0.22 * blurred, 0.0, 255.0)
                        pred_patch = _color_match_patch(pred_patch, ref_patch_f, canon_mask)

                        if prev_pred_patch is not None and gate > 0.2:
                            pred_patch = 0.88 * pred_patch + 0.12 * prev_pred_patch
                        prev_pred_patch = pred_patch

                        gated_patch = gate * pred_patch + (1.0 - gate) * ref_patch_f
                        warped_full = cv2.warpAffine(
                            gated_patch,
                            M_inv,
                            (out_w, out_h),
                            flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_REPLICATE,
                        )
                        frame_bgr_f = base_bgr_f.copy()
                        frame_bgr_f[roi_y1:roi_y2, roi_x1:roi_x2] = (
                            roi_mask * warped_full[roi_y1:roi_y2, roi_x1:roi_x2]
                            + (1.0 - roi_mask) * roi_base_f
                        )
                        frame_u8 = np.clip(frame_bgr_f, 0.0, 255.0).astype(np.uint8)
                    else:
                        wx1, wy1, wx2, wy2 = face_info.wav2lip_crop
                        cw, ch = wx2 - wx1, wy2 - wy1
                        pred_patch = cv2.resize(pred_bgr_96, (cw, ch), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
                        gated_patch = gate * pred_patch + (1.0 - gate) * ref_patch_f
                        mask_r = cv2.resize(canon_mask[:, :, 0], (cw, ch))[:, :, None]
                        frame_bgr_f = base_bgr_f.copy()
                        frame_bgr_f[wy1:wy2, wx1:wx2] = mask_r * gated_patch + (1.0 - mask_r) * ref_patch_f
                        frame_u8 = np.clip(frame_bgr_f, 0.0, 255.0).astype(np.uint8)

                    # Apply natural eye blink when active
                    blink_amt = float(blinks[frame_idx])
                    if blink_amt > 0.03 and face_info.left_eye_lids and face_info.right_eye_lids:
                        _apply_eye_blink(frame_u8, face_info.left_eye_lids[0], face_info.left_eye_lids[1], blink_amt)
                        _apply_eye_blink(frame_u8, face_info.right_eye_lids[0], face_info.right_eye_lids[1], blink_amt)

                    # Apply subtle speech-coupled head/studio motion (with overscan so borders never appear)
                    if natural_motion:
                        M_mot = cv2.getRotationMatrix2D(
                            (out_w * 0.5, out_h * 0.42),
                            float(ang_traj[frame_idx]),
                            float(scl_traj[frame_idx]),
                        )
                        M_mot[0, 2] += float(dx_traj[frame_idx])
                        M_mot[1, 2] += float(dy_traj[frame_idx])
                        frame_u8 = cv2.warpAffine(
                            frame_u8, M_mot, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
                        )

                    # Composite fixed AI watermark after motion
                    final_bgr_f = wm_alpha * wm_bgr + (1.0 - wm_alpha) * frame_u8.astype(np.float32)
                    final_u8 = np.clip(final_bgr_f, 0.0, 255.0).astype(np.uint8)

                    assert proc.stdin is not None
                    try:
                        proc.stdin.write(final_u8.tobytes())
                    except (BrokenPipeError, OSError) as pipe_exc:
                        stderr_bytes = proc.stderr.read() if proc.stderr else b""
                        err_txt = stderr_bytes.decode("utf-8", errors="ignore")[-400:].strip()
                        raise RuntimeError(
                            f"فشل تمرير الإطارات إلى FFmpeg: {err_txt or pipe_exc}"
                        ) from pipe_exc

                if progress_cb is not None:
                    pct = 55 + int(40 * (end / num_frames))
                    progress_cb(pct, f"جارٍ مزامنة الشفاه وتحريك الملامح... ({end}/{num_frames} إطار)")

            assert proc.stdin is not None
            try:
                proc.stdin.close()
            except (BrokenPipeError, OSError):
                pass
            stderr_bytes = proc.stderr.read() if proc.stderr else b""
            ret = proc.wait(timeout=120)
            if ret != 0 or not output_mp4_path.exists():
                err_txt = stderr_bytes.decode("utf-8", errors="ignore")[-400:]
                raise RuntimeError(f"فشل تصدير ملف MP4 عبر FFmpeg: {err_txt}")
        except Exception:
            if proc.poll() is None:
                proc.kill()
            raise

        if progress_cb is not None:
            progress_cb(100, "اكتمل توليد الفيديو بنجاح.")

        return audio_duration


lipsync_engine = Wav2LipOnnxEngine()
