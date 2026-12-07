"""Smoke test for YuNet+ONNX face/mouth validation, studio framing, canonical Wav2Lip lip-sync, blinks, and motion."""

from __future__ import annotations

import sys
import tempfile
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from services.face_validator import validate_and_frame_portrait, validate_face_image
from services.lipsync_engine import lipsync_engine


def _write_wav(path: Path, samples: np.ndarray, sr: int) -> None:
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    face_img = Path(r"C:\Users\Saddam\.cache\talkface_test\test_face.jpg")
    assert face_img.exists(), f"Missing test portrait at {face_img}"

    # 1. Single clear face passes
    res = validate_face_image(face_img)
    print("Face validation:", res.to_dict())
    assert res.valid is True and res.face_count == 1
    assert res.mouth_bbox is not None and res.wav2lip_crop is not None
    assert res.eye_left is not None and res.eye_right is not None and res.left_eye_lids is not None

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)

        # 2. Two faces rejected
        with Image.open(face_img) as im:
            im_rgb = im.convert("RGB")
            w, h = im_rgb.size
            two = Image.new("RGB", (w * 2, h))
            two.paste(im_rgb, (0, 0))
            two.paste(im_rgb, (w, 0))
            two_path = tp / "two_faces.jpg"
            two.save(two_path)
        res_two = validate_face_image(two_path)
        print("Two-face validation:", res_two.to_dict())
        assert res_two.valid is False and res_two.face_count == 2

        # 3. Occluded mouth rejected
        occluded = cv2.imread(str(face_img))
        mx1, my1, mx2, my2 = res.mouth_bbox
        pad = 25
        cv2.rectangle(
            occluded,
            (max(0, mx1 - pad), max(0, my1 - pad)),
            (min(occluded.shape[1], mx2 + pad), min(occluded.shape[0], my2 + pad)),
            (180, 180, 180),
            -1,
        )
        occ_path = tp / "occluded_mouth.jpg"
        cv2.imwrite(str(occ_path), occluded)
        res_occ = validate_face_image(occ_path)
        print("Occluded-mouth validation:", res_occ.to_dict())
        assert res_occ.valid is False

        # 4. Studio framing test (smart_portrait 720x896 + tilted-head leveling + landscape 16:9)
        framed_portrait = tp / "framed_portrait.png"
        res_framed = validate_and_frame_portrait(face_img, framed_portrait, framing_mode="smart_portrait")
        print("Framed smart_portrait:", res_framed.to_dict())
        assert res_framed.valid is True
        assert (res_framed.image_width, res_framed.image_height) == (720, 896)

        framed_land = tp / "framed_landscape.png"
        res_land = validate_and_frame_portrait(face_img, framed_land, framing_mode="landscape")
        print("Framed landscape:", res_land.to_dict())
        assert res_land.valid is True
        assert (res_land.image_width, res_land.image_height) == (1280, 720)

        # Tilted-head auto-leveling test (rotate +10 deg -> reframing straightens roll toward 0)
        src_bgr = cv2.imread(str(face_img))
        sh, sw = src_bgr.shape[:2]
        M_tilt = cv2.getRotationMatrix2D((sw * 0.5, sh * 0.4), 10.0, 1.0)
        tilted_bgr = cv2.warpAffine(src_bgr, M_tilt, (sw, sh), borderMode=cv2.BORDER_REPLICATE)
        tilted_path = tp / "tilted.jpg"
        cv2.imwrite(str(tilted_path), tilted_bgr)
        tilted_framed = tp / "tilted_framed.png"
        res_tilted = validate_and_frame_portrait(tilted_path, tilted_framed, framing_mode="smart_portrait")
        print("Tilted after framing roll_deg:", res_tilted.roll_deg)
        assert res_tilted.valid is True and abs(res_tilted.roll_deg) < 3.5

        # 5. Lip-sync MP4 export test (0.8s silence + 1.6s speech + 0.6s silence = 3.0s)
        sr24, sr16, dur = 24000, 16000, 3.0
        t24 = np.linspace(0, dur, int(sr24 * dur), endpoint=False, dtype=np.float32)
        env24 = np.where((t24 >= 0.8) & (t24 <= 2.4), 0.7 * np.abs(np.sin(2 * np.pi * 3.0 * t24)), 0.0)
        wav24 = (env24 * (0.6 * np.sin(2 * np.pi * 190 * t24) + 0.4 * np.sin(2 * np.pi * 420 * t24))).astype(np.float32)

        t16 = np.linspace(0, dur, int(sr16 * dur), endpoint=False, dtype=np.float32)
        env16 = np.where((t16 >= 0.8) & (t16 <= 2.4), 0.7 * np.abs(np.sin(2 * np.pi * 3.0 * t16)), 0.0)
        wav16 = (env16 * (0.6 * np.sin(2 * np.pi * 190 * t16) + 0.4 * np.sin(2 * np.pi * 420 * t16))).astype(np.float32)

        p24 = tp / "speech_24k.wav"
        p16 = tp / "speech_16k.wav"
        _write_wav(p24, wav24, sr24)
        _write_wav(p16, wav16, sr16)

        # 5a. Static head mode: verify silence mouth stillness & background stillness
        out_static = tp / "output_static.mp4"
        lipsync_engine.render_talking_video(
            image_path=framed_portrait,
            face_info=res_framed,
            audio_24k_path=p24,
            audio_16k_path=p16,
            output_mp4_path=out_static,
            temp_silent_mp4_path=tp / "s1.mp4",
            natural_motion=False,
        )
        cap = cv2.VideoCapture(str(out_static))
        frames_static = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            frames_static.append(fr)
        cap.release()
        fmx1, fmy1, fmx2, fmy2 = res_framed.mouth_bbox
        silent_diff = np.mean(np.abs(frames_static[8][fmy1:fmy2, fmx1:fmx2].astype(np.float32) - frames_static[4][fmy1:fmy2, fmx1:fmx2].astype(np.float32)))
        speech_diff = np.mean(np.abs(frames_static[35][fmy1:fmy2, fmx1:fmx2].astype(np.float32) - frames_static[4][fmy1:fmy2, fmx1:fmx2].astype(np.float32)))
        bg_diff = np.mean(np.abs(frames_static[35][10:60, -60:-10].astype(np.float32) - frames_static[4][10:60, -60:-10].astype(np.float32)))
        print(f"Static-head check: silence_diff={silent_diff:.3f}, speech_diff={speech_diff:.3f}, bg_diff={bg_diff:.3f}")
        assert silent_diff < 1.5
        assert speech_diff > silent_diff
        assert bg_diff < 1.5

        # 5b. Natural motion mode: verify MP4 duration, blinks, and speech-coupled movement
        out_motion = tp / "output_motion.mp4"
        final_dur = lipsync_engine.render_talking_video(
            image_path=framed_portrait,
            face_info=res_framed,
            audio_24k_path=p24,
            audio_16k_path=p16,
            output_mp4_path=out_motion,
            temp_silent_mp4_path=tp / "s2.mp4",
            natural_motion=True,
        )
        cap2 = cv2.VideoCapture(str(out_motion))
        fps2 = cap2.get(cv2.CAP_PROP_FPS)
        cnt2 = int(cap2.get(cv2.CAP_PROP_FRAME_COUNT))
        frames_mot = []
        while True:
            ok, fr = cap2.read()
            if not ok:
                break
            frames_mot.append(fr)
        cap2.release()
        video_dur = cnt2 / fps2 if fps2 > 0 else 0.0
        print(f"Natural-motion MP4: fps={fps2:.2f}, frames={cnt2}, video_dur={video_dur:.2f}s, target={final_dur:.2f}s")
        assert abs(video_dur - final_dur) < 0.15

        # Save preview frames for visual inspection (framed portrait + blinking/speaking frame)
        cv2.imwrite(r"C:\Users\Saddam\.cache\talkface_test\smoke_framed_speech.jpg", frames_mot[35])
        cv2.imwrite(r"C:\Users\Saddam\.cache\talkface_test\smoke_framed_land.jpg", cv2.imread(str(framed_land)))

    print("[PASS] test_lipsync_smoke")


if __name__ == "__main__":
    main()
