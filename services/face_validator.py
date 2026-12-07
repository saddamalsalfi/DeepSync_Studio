"""Face/mouth validation, 478-point landmark extraction (YuNet + ONNX), and studio portrait framing."""

from __future__ import annotations

import math
import os
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import cv2
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from PIL import Image, ImageOps

from config import (
    FACE_DETECTOR_PATH,
    FACE_DETECTOR_URL,
    FACE_LANDMARKS_FILENAME,
    FACE_LANDMARKS_HF_REPO,
    FACE_LANDMARKS_PATH,
    FACE_MIN_BLUR_LAPLACIAN,
    FACE_MIN_HEIGHT_PX,
    FACE_MIN_WIDTH_PX,
    FRAMING_PRESETS,
    MODELS_CACHE_DIR,
)

# MediaPipe canonical FaceMesh landmark indices
FACE_OVAL_INDICES = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
    397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
    172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109,
]
MOUTH_OUTER_INDICES = [
    61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291,
    409, 270, 269, 267, 0, 37, 39, 40, 185,
]
LEFT_EYE_INDICES = [33, 133, 159, 145]
RIGHT_EYE_INDICES = [362, 263, 386, 374]
LEFT_EYE_UPPER_LID = [33, 246, 161, 160, 159, 158, 157, 173, 133]
LEFT_EYE_LOWER_LID = [33, 7, 163, 144, 145, 153, 154, 155, 133]
RIGHT_EYE_UPPER_LID = [362, 398, 384, 385, 386, 387, 388, 466, 263]
RIGHT_EYE_LOWER_LID = [362, 382, 381, 380, 374, 373, 390, 249, 263]


@dataclass
class FaceValidationResult:
    valid: bool
    face_count: int
    message_ar: str
    warnings_ar: list[str]
    image_width: int = 0
    image_height: int = 0
    face_bbox: tuple[int, int, int, int] | None = None
    mouth_bbox: tuple[int, int, int, int] | None = None
    wav2lip_crop: tuple[int, int, int, int] | None = None
    lower_face_polygon: list[tuple[int, int]] | None = None
    sharpness: float = 0.0
    roll_deg: float = 0.0
    framing_mode: str = "smart_portrait"
    # Canonical geometry for affine Wav2Lip alignment & natural eye blinks
    eye_left: tuple[float, float] | None = None
    eye_right: tuple[float, float] | None = None
    mouth_center: tuple[float, float] | None = None
    chin_point: tuple[float, float] | None = None
    left_eye_lids: tuple[list[tuple[float, float]], list[tuple[float, float]]] | None = None
    right_eye_lids: tuple[list[tuple[float, float]], list[tuple[float, float]]] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "face_count": self.face_count,
            "message_ar": self.message_ar,
            "warnings_ar": self.warnings_ar,
            "image_width": self.image_width,
            "image_height": self.image_height,
            "face_bbox": list(self.face_bbox) if self.face_bbox else None,
            "mouth_bbox": list(self.mouth_bbox) if self.mouth_bbox else None,
            "sharpness": round(self.sharpness, 2),
            "roll_deg": round(self.roll_deg, 1),
            "framing_mode": self.framing_mode,
        }


_model_lock = threading.Lock()
_yunet_detector = None
_landmarks_session: ort.InferenceSession | None = None


def _ensure_models() -> tuple[Path, Path]:
    MODELS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not FACE_DETECTOR_PATH.exists() or FACE_DETECTOR_PATH.stat().st_size < 50_000:
        urllib.request.urlretrieve(FACE_DETECTOR_URL, str(FACE_DETECTOR_PATH))
    if not FACE_LANDMARKS_PATH.exists() or FACE_LANDMARKS_PATH.stat().st_size < 1_000_000:
        hf_hub_download(
            repo_id=FACE_LANDMARKS_HF_REPO,
            filename=FACE_LANDMARKS_FILENAME,
            local_dir=str(MODELS_CACHE_DIR),
        )
    return FACE_DETECTOR_PATH, FACE_LANDMARKS_PATH


def _get_detectors():
    global _yunet_detector, _landmarks_session
    if _yunet_detector is not None and _landmarks_session is not None:
        return _yunet_detector, _landmarks_session
    with _model_lock:
        if _yunet_detector is None or _landmarks_session is None:
            det_path, lm_path = _ensure_models()
            _yunet_detector = cv2.FaceDetectorYN.create(
                str(det_path),
                "",
                (320, 320),
                score_threshold=0.65,
                nms_threshold=0.3,
                top_k=20,
            )
            opts = ort.SessionOptions()
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            _landmarks_session = ort.InferenceSession(
                str(lm_path),
                sess_options=opts,
                providers=["CPUExecutionProvider"],
            )
    return _yunet_detector, _landmarks_session


def load_oriented_rgb_image(image_path: Path, max_dim: int = 1600) -> np.ndarray:
    """Load an image respecting EXIF orientation and return RGB uint8 array."""
    with Image.open(image_path) as pil_img:
        pil_img = ImageOps.exif_transpose(pil_img)
        if pil_img.mode != "RGB":
            pil_img = pil_img.convert("RGB")
        w, h = pil_img.size
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            new_w = max(2, int(round(w * scale)) // 2 * 2)
            new_h = max(2, int(round(h * scale)) // 2 * 2)
            pil_img = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        return np.array(pil_img, dtype=np.uint8)


def _detect_faces_and_landmarks(rgb: np.ndarray) -> tuple[np.ndarray | None, np.ndarray | None, float]:
    """
    Detect all faces using YuNet and extract 478 landmarks via ONNX for the primary face.
    Returns (faces_array, landmarks_478_xy, face_flag_score).
    """
    h, w = rgb.shape[:2]
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    detector, lm_sess = _get_detectors()

    with _model_lock:
        detector.setInputSize((w, h))
        _, faces = detector.detect(bgr)

    if faces is None or len(faces) == 0:
        return None, None, 0.0

    # Filter out tiny spurious background detections (< 12% of largest face)
    areas = faces[:, 2] * faces[:, 3]
    max_area = float(np.max(areas))
    valid_faces = faces[(areas >= 0.12 * max_area) & (faces[:, 14] >= 0.65)]
    if len(valid_faces) == 0:
        valid_faces = faces[:1]

    if len(valid_faces) > 1:
        return valid_faces, None, float(valid_faces[0, 14])

    # Extract padded square ROI for 478-point landmark prediction
    fx, fy, fw, fh = valid_faces[0][:4]
    cx = float(fx + fw * 0.5)
    cy = float(fy + fh * 0.52)
    side = float(max(fw, fh) * 1.48)
    half = side * 0.5

    x1, y1 = int(round(cx - half)), int(round(cy - half))
    x2, y2 = int(round(cx + half)), int(round(cy + half))

    # Pad cleanly with border replication if ROI extends outside image boundaries
    pad_l = max(0, -x1)
    pad_t = max(0, -y1)
    pad_r = max(0, x2 - w)
    pad_b = max(0, y2 - h)

    if pad_l or pad_t or pad_r or pad_b:
        rgb_padded = cv2.copyMakeBorder(rgb, pad_t, pad_b, pad_l, pad_r, cv2.BORDER_REPLICATE)
        crop = rgb_padded[y1 + pad_t : y2 + pad_t, x1 + pad_l : x2 + pad_l]
    else:
        crop = rgb[y1:y2, x1:x2]

    crop_256 = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    inp_name = lm_sess.get_inputs()[0].name
    outputs = lm_sess.run(None, {inp_name: crop_256[None, ...]})
    pts_3d = outputs[0].reshape(478, 3)
    face_flag = float(outputs[1].item()) if len(outputs) > 1 else 1.0

    # Map back to image pixel coordinates
    roi_w = float(x2 - x1)
    roi_h = float(y2 - y1)
    pts_xy = np.empty((478, 2), dtype=np.float32)
    pts_xy[:, 0] = x1 + (pts_3d[:, 0] / 256.0) * roi_w
    pts_xy[:, 1] = y1 + (pts_3d[:, 1] / 256.0) * roi_h

    return valid_faces, pts_xy, face_flag


def _validate_from_rgb(rgb: np.ndarray, framing_mode: str = "smart_portrait") -> FaceValidationResult:
    h, w = rgb.shape[:2]
    faces, pts, face_flag = _detect_faces_and_landmarks(rgb)

    if faces is None or len(faces) == 0:
        return FaceValidationResult(
            valid=False,
            face_count=0,
            message_ar="لم يتم اكتشاف أي وجه في الصورة. يرجى اختيار صورة واضحة يظهر فيها وجه أمامي بالكامل.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            framing_mode=framing_mode,
        )

    face_count = len(faces)
    if face_count > 1:
        return FaceValidationResult(
            valid=False,
            face_count=face_count,
            message_ar=f"تم اكتشاف {face_count} وجوه في الصورة. يرجى اختيار صورة تحتوي على وجه واحد فقط.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            framing_mode=framing_mode,
        )

    if pts is None or face_flag < 0.1:
        return FaceValidationResult(
            valid=False,
            face_count=1,
            message_ar="تعذّر تحديد معالم الوجه والفم بوضوح. يرجى اختيار صورة أمامية أوضح.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            framing_mode=framing_mode,
        )

    oval_pts = pts[FACE_OVAL_INDICES]
    fx1 = int(np.floor(np.min(oval_pts[:, 0])))
    fy1 = int(np.floor(np.min(oval_pts[:, 1])))
    fx2 = int(np.ceil(np.max(oval_pts[:, 0])))
    fy2 = int(np.ceil(np.max(oval_pts[:, 1])))

    face_w = fx2 - fx1
    face_h = fy2 - fy1
    if face_w < FACE_MIN_WIDTH_PX or face_h < FACE_MIN_HEIGHT_PX:
        return FaceValidationResult(
            valid=False,
            face_count=1,
            message_ar="حجم الوجه في الصورة صغير جدًا. يرجى استخدام صورة أقرب وأكثر وضوحًا.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            face_bbox=(max(0, fx1), max(0, fy1), min(w, fx2), min(h, fy2)),
            framing_mode=framing_mode,
        )

    mouth_pts = pts[MOUTH_OUTER_INDICES]
    mx1 = float(np.min(mouth_pts[:, 0]))
    my1 = float(np.min(mouth_pts[:, 1]))
    mx2 = float(np.max(mouth_pts[:, 0]))
    my2 = float(np.max(mouth_pts[:, 1]))

    margin = 4.0
    if mx1 < margin or my1 < margin or mx2 > (w - margin) or my2 > (h - margin):
        return FaceValidationResult(
            valid=False,
            face_count=1,
            message_ar="تعذّر تحديد الفم بالكامل لأنه قريب جدًا من حافة الصورة أو مقصوص. يرجى اختيار صورة أوضح يظهر فيها الوجه والفم بالكامل.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            face_bbox=(max(0, fx1), max(0, fy1), min(w, fx2), min(h, fy2)),
            framing_mode=framing_mode,
        )

    mouth_w = mx2 - mx1
    mouth_h = my2 - my1
    if mouth_w < 20 or mouth_h < 5:
        return FaceValidationResult(
            valid=False,
            face_count=1,
            message_ar="تعذّر تحديد الفم بوضوح الكافي في هذه الصورة. يرجى اختيار صورة أمامية أوضح.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            face_bbox=(max(0, fx1), max(0, fy1), min(w, fx2), min(h, fy2)),
            framing_mode=framing_mode,
        )

    # Eyes & head pose checks (yaw & roll)
    left_eye_center = np.mean(pts[LEFT_EYE_INDICES], axis=0)
    right_eye_center = np.mean(pts[RIGHT_EYE_INDICES], axis=0)
    # Note: image-left eye has smaller x than image-right eye
    if left_eye_center[0] > right_eye_center[0]:
        left_eye_center, right_eye_center = right_eye_center, left_eye_center

    nose_tip = pts[1]
    eye_vec = right_eye_center - left_eye_center
    eye_dist = float(np.linalg.norm(eye_vec))
    mid_eye = 0.5 * (left_eye_center + right_eye_center)
    yaw_ratio = abs(float(nose_tip[0]) - float(mid_eye[0])) / max(eye_dist, 1.0)
    roll_deg = math.degrees(math.atan2(float(eye_vec[1]), max(float(eye_vec[0]), 1e-5)))

    if yaw_ratio > 0.62:
        return FaceValidationResult(
            valid=False,
            face_count=1,
            message_ar="الوجه مائل بشدة إلى الجانب مما يصعّب تحديد الفم ومزامنة الشفاه. يرجى اختيار صورة أمامية أوضح.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            face_bbox=(max(0, fx1), max(0, fy1), min(w, fx2), min(h, fy2)),
            roll_deg=roll_deg,
            framing_mode=framing_mode,
        )

    cx1, cy1 = max(0, fx1), max(0, fy1)
    cx2, cy2 = min(w, fx2), min(h, fy2)
    face_gray = cv2.cvtColor(rgb[cy1:cy2, cx1:cx2], cv2.COLOR_RGB2GRAY)
    sharpness = float(cv2.Laplacian(face_gray, cv2.CV_64F).var()) if face_gray.size else 0.0

    # Strict interior mouth contrast & vertical lip-line gradient (catches occluded/masked mouths)
    mcx1, mcy1 = max(0, int(mx1)), max(0, int(my1))
    mcx2, mcy2 = min(w, int(mx2)), min(h, int(my2))
    mouth_gray = cv2.cvtColor(rgb[mcy1:mcy2, mcx1:mcx2], cv2.COLOR_RGB2GRAY)
    mouth_std = float(np.std(mouth_gray)) if mouth_gray.size else 0.0
    mouth_dy = (
        float(np.mean(np.abs(cv2.Sobel(mouth_gray, cv2.CV_64F, 0, 1, ksize=3))))
        if mouth_gray.shape[0] >= 3 and mouth_gray.shape[1] >= 3
        else 0.0
    )
    if mouth_std < 7.0 or mouth_dy < 10.0:
        return FaceValidationResult(
            valid=False,
            face_count=1,
            message_ar="تعذّر تحديد ملامح الفم بوضوح (قد يكون مغطى أو منخفض التباين). يرجى اختيار صورة أوضح.",
            warnings_ar=[],
            image_width=w,
            image_height=h,
            face_bbox=(cx1, cy1, cx2, cy2),
            mouth_bbox=(int(mx1), int(my1), int(mx2), int(my2)),
            sharpness=sharpness,
            roll_deg=roll_deg,
            framing_mode=framing_mode,
        )

    warnings: list[str] = []
    if sharpness < FACE_MIN_BLUR_LAPLACIAN:
        warnings.append("الصورة ضبابية قليلًا؛ يُنصح بصورة أكثر حدة للحصول على مزامنة شفاه أدق.")
    if yaw_ratio > 0.35:
        warnings.append("الوجه مائل قليلًا؛ للحصول على أفضل مزامنة شفاه يُفضّل صورة أمامية مباشرة.")

    pad_top = int(face_h * 0.04)
    pad_bottom = int(face_h * 0.12)
    pad_side = int(face_w * 0.06)
    wx1 = max(0, fx1 - pad_side)
    wy1 = max(0, fy1 - pad_top)
    wx2 = min(w, fx2 + pad_side)
    wy2 = min(h, fy2 + pad_bottom)

    mouth_center = np.mean(mouth_pts, axis=0)
    chin_pt = pts[152]
    nose_base_y = float(pts[2][1])
    hx_pad = max(12.0, mouth_w * 0.28)
    hy_top = max(8.0, (mouth_center[1] - nose_base_y) * 0.48)
    hy_bot = max(14.0, (float(chin_pt[1]) - float(mouth_center[1])) * 0.80)

    cx_m, cy_m = float(mouth_center[0]), float(mouth_center[1])
    mouth_half_w = mouth_w * 0.5 + hx_pad
    shield_pts = np.array(
        [
            [cx_m, cy_m - hy_top],
            [cx_m + mouth_half_w * 0.78, cy_m - hy_top * 0.6],
            [cx_m + mouth_half_w, cy_m + hy_bot * 0.15],
            [cx_m + mouth_half_w * 0.65, cy_m + hy_bot * 0.85],
            [cx_m, cy_m + hy_bot],
            [cx_m - mouth_half_w * 0.65, cy_m + hy_bot * 0.85],
            [cx_m - mouth_half_w, cy_m + hy_bot * 0.15],
            [cx_m - mouth_half_w * 0.78, cy_m - hy_top * 0.6],
        ],
        dtype=np.int32,
    )
    polygon = [(int(px), int(py)) for px, py in shield_pts]

    l_up = [(float(pts[idx][0]), float(pts[idx][1])) for idx in LEFT_EYE_UPPER_LID]
    l_lo = [(float(pts[idx][0]), float(pts[idx][1])) for idx in LEFT_EYE_LOWER_LID]
    r_up = [(float(pts[idx][0]), float(pts[idx][1])) for idx in RIGHT_EYE_UPPER_LID]
    r_lo = [(float(pts[idx][0]), float(pts[idx][1])) for idx in RIGHT_EYE_LOWER_LID]

    return FaceValidationResult(
        valid=True,
        face_count=1,
        message_ar="تم التحقق من وجود وجه واحد واضح وتحديد الفم بنجاح.",
        warnings_ar=warnings,
        image_width=w,
        image_height=h,
        face_bbox=(cx1, cy1, cx2, cy2),
        mouth_bbox=(int(mx1), int(my1), int(mx2), int(my2)),
        wav2lip_crop=(wx1, wy1, wx2, wy2),
        lower_face_polygon=polygon,
        sharpness=sharpness,
        roll_deg=roll_deg,
        framing_mode=framing_mode,
        eye_left=(float(left_eye_center[0]), float(left_eye_center[1])),
        eye_right=(float(right_eye_center[0]), float(right_eye_center[1])),
        mouth_center=(cx_m, cy_m),
        chin_point=(float(chin_pt[0]), float(chin_pt[1])),
        left_eye_lids=(l_up, l_lo),
        right_eye_lids=(r_up, r_lo),
    )


def validate_face_image(image_path: Path) -> FaceValidationResult:
    """Validate that an image contains one clear face with a detectable mouth."""
    try:
        rgb = load_oriented_rgb_image(image_path, max_dim=1280)
    except Exception as exc:
        return FaceValidationResult(
            valid=False,
            face_count=0,
            message_ar=f"تعذّر قراءة ملف الصورة. تأكد من أن الملف صورة صالحة (JPG/PNG/WebP). ({exc})",
            warnings_ar=[],
        )
    return _validate_from_rgb(rgb, framing_mode="original")


def validate_and_frame_portrait(
    raw_image_path: Path,
    framed_out_path: Path,
    framing_mode: str = "smart_portrait",
) -> FaceValidationResult:
    """
    Validate raw photo and professionally reframe/level it according to `framing_mode`,
    saving the studio-framed portrait to `framed_out_path` and returning its FaceValidationResult.
    """
    if framing_mode not in FRAMING_PRESETS:
        framing_mode = "smart_portrait"

    try:
        rgb = load_oriented_rgb_image(raw_image_path, max_dim=1600)
    except Exception as exc:
        return FaceValidationResult(
            valid=False,
            face_count=0,
            message_ar=f"تعذّر قراءة ملف الصورة. تأكد من أن الملف صورة صالحة (JPG/PNG/WebP). ({exc})",
            warnings_ar=[],
            framing_mode=framing_mode,
        )

    raw_val = _validate_from_rgb(rgb, framing_mode=framing_mode)
    if not raw_val.valid:
        return raw_val

    preset = FRAMING_PRESETS[framing_mode]
    target_size = preset["size"]

    # If "original", keep original aspect ratio (capped at 1280px, even dimensions)
    if target_size is None or raw_val.eye_left is None or raw_val.eye_right is None or raw_val.chin_point is None:
        h, w = rgb.shape[:2]
        if max(w, h) > 1280:
            scale = 1280.0 / float(max(w, h))
            nw = max(2, int(round(w * scale)) // 2 * 2)
            nh = max(2, int(round(h * scale)) // 2 * 2)
            rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        else:
            nw, nh = w - (w % 2), h - (h % 2)
            rgb = rgb[:nh, :nw]
        Image.fromarray(rgb).save(framed_out_path, format="PNG")
        return _validate_from_rgb(rgb, framing_mode=framing_mode)

    target_w, target_h = target_size
    h, w = rgb.shape[:2]

    # For smart_portrait, adapt landscape inputs to 4:3 (960x720) so we never invent artificial top/side borders
    if framing_mode == "smart_portrait" and (w / float(h)) > 1.15:
        target_w, target_h = 960, 720

    le = np.array(raw_val.eye_left, dtype=np.float32)
    re = np.array(raw_val.eye_right, dtype=np.float32)
    eye_mid = 0.5 * (le + re)
    chin = np.array(raw_val.chin_point, dtype=np.float32)
    eye_to_chin = float(np.linalg.norm(chin - eye_mid))
    est_head_h = max(40.0, eye_to_chin * 1.85)

    # Gentle studio roll leveling if head is tilted (2°..18°)
    roll_deg = raw_val.roll_deg
    corr_deg = 0.0
    if 1.8 <= abs(roll_deg) <= 20.0:
        corr_deg = -max(-14.0, min(14.0, roll_deg * 0.85))

    desired_head_h = target_h * float(preset["face_h_ratio"])
    ideal_scale = float(np.clip(desired_head_h / est_head_h, 0.35, 2.2))

    # Minimum scale needed for 100% real-pixel coverage (no artificial blurred edges!)
    min_cover_scale = max(target_w / float(w), target_h / float(h))
    # Only use full cover_scale if it doesn't zoom in excessively on the head (>58% of frame height)
    if est_head_h * min_cover_scale <= target_h * 0.58:
        scale = max(ideal_scale, min_cover_scale)
    else:
        scale = ideal_scale

    dest_eye_x = target_w * 0.50
    dest_eye_y = target_h * float(preset["eye_y_ratio"])

    angle_rad = math.radians(corr_deg)
    cos_a = scale * math.cos(angle_rad)
    sin_a = scale * math.sin(angle_rad)

    # Compute raw bounding corners after rotation+scale to clamp translation cleanly inside source image
    corners = np.array([[0, 0], [w, 0], [0, h], [w, h]], dtype=np.float32)
    rot_corners_x = cos_a * corners[:, 0] - sin_a * corners[:, 1]
    rot_corners_y = sin_a * corners[:, 0] + cos_a * corners[:, 1]
    min_rx, max_rx = float(np.min(rot_corners_x)), float(np.max(rot_corners_x))
    min_ry, max_ry = float(np.min(rot_corners_y)), float(np.max(rot_corners_y))

    tx = dest_eye_x - (cos_a * float(eye_mid[0]) - sin_a * float(eye_mid[1]))
    ty = dest_eye_y - (sin_a * float(eye_mid[0]) + cos_a * float(eye_mid[1]))

    # Clamp tx/ty if scaled image covers target_w / target_h (keeps 100% real photo with zero artificial edges)
    if (max_rx - min_rx) >= target_w - 1.0:
        tx = float(np.clip(tx, target_w - max_rx, -min_rx))
    if (max_ry - min_ry) >= target_h - 1.0:
        ty = float(np.clip(ty, target_h - max_ry, -min_ry))

    M = np.array([[cos_a, -sin_a, tx], [sin_a, cos_a, ty]], dtype=np.float32)

    # Fallback studio-bokeh backdrop only used if explicit aspect ratio cannot cover without cropping head
    bg_scale = max(target_w / float(w), target_h / float(h))
    bg_w = max(target_w, int(math.ceil(w * bg_scale)))
    bg_h = max(target_h, int(math.ceil(h * bg_scale)))
    bg_resized = cv2.resize(rgb, (bg_w, bg_h), interpolation=cv2.INTER_AREA)
    bx1 = (bg_w - target_w) // 2
    by1 = (bg_h - target_h) // 2
    bg_crop = bg_resized[by1 : by1 + target_h, bx1 : bx1 + target_w].astype(np.float32)
    bg_blur = cv2.GaussianBlur(bg_crop, (0, 0), sigmaX=max(24.0, target_w * 0.045))
    bg_blur = np.clip(bg_blur * 0.72, 0.0, 255.0)

    interp = cv2.INTER_LANCZOS4 if scale >= 1.0 else cv2.INTER_AREA
    fg_warped = cv2.warpAffine(
        rgb, M, (target_w, target_h), flags=interp, borderMode=cv2.BORDER_REPLICATE
    ).astype(np.float32)

    src_ones = np.ones((h, w), dtype=np.float32)
    valid_mask = cv2.warpAffine(
        src_ones, M, (target_w, target_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0
    )
    if float(np.min(valid_mask)) >= 0.99:
        # 100% real pixels — no blending needed!
        framed_rgb = np.clip(fg_warped, 0.0, 255.0).astype(np.uint8)
    else:
        # Smooth wide gradient feather into studio bokeh so there's no hard rectangular border
        dist_in = cv2.distanceTransform((valid_mask > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        feather_px = max(24.0, min(target_w, target_h) * 0.08)
        soft_mask = np.clip(dist_in / feather_px, 0.0, 1.0)
        soft_mask = (soft_mask * soft_mask * (3.0 - 2.0 * soft_mask))[:, :, None]
        framed_rgb = np.clip(soft_mask * fg_warped + (1.0 - soft_mask) * bg_blur, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(framed_rgb).save(framed_out_path, format="PNG")

    framed_val = _validate_from_rgb(framed_rgb, framing_mode=framing_mode)
    if not framed_val.valid:
        # Fallback cleanly to original dimensions if extreme framing clipped mouth
        Image.fromarray(rgb[: h - (h % 2), : w - (w % 2)]).save(framed_out_path, format="PNG")
        return _validate_from_rgb(rgb[: h - (h % 2), : w - (w % 2)], framing_mode="original")

    if abs(corr_deg) >= 1.5:
        framed_val.message_ar = "تم التحقق من الوجه والفم وتأطير الصورة وتسويتها باحترافية."
    else:
        framed_val.message_ar = "تم التحقق من الوجه والفم وتأطير الصورة باحترافية."
    return framed_val
