"""FastAPI web application for Arabic/English talking-head video generation."""

from __future__ import annotations

import logging
import os
import shutil
import threading
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import FRAMING_PRESETS, MAX_TEXT_LENGTH, SESSION_TTL_SECONDS, SESSIONS_ROOT_DIR, STATIC_DIR
from services.audio_validator import AudioValidationResult, validate_and_prepare_audio
from services.face_validator import FaceValidationResult, validate_and_frame_portrait
from services.lipsync_engine import lipsync_engine
from services.text_processor import analyze_and_normalize, detect_language
from services.tts_engine import tts_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("talkface")


@dataclass
class SessionState:
    session_id: str
    session_dir: Path
    created_at: float = field(default_factory=time.time)
    last_active_at: float = field(default_factory=time.time)
    raw_image_path: Path | None = None
    image_path: Path | None = None
    framing_mode: str = "smart_portrait"
    face_info: FaceValidationResult | None = None
    audio_wav_path: Path | None = None
    audio_info: AudioValidationResult | None = None
    job_ids: list[str] = field(default_factory=list)


@dataclass
class JobState:
    job_id: str
    session_id: str
    status: str = "queued"  # queued | running | completed | failed
    progress: int = 0
    stage_ar: str = "في انتظار بدء المعالجة..."
    error_ar: str | None = None
    video_path: Path | None = None
    duration_sec: float | None = None
    language: str = "ar"
    normalized_text: str = ""
    created_at: float = field(default_factory=time.time)


_state_lock = threading.Lock()
_sessions: dict[str, SessionState] = {}
_jobs: dict[str, JobState] = {}


def _safe_remove(path: Path | None) -> None:
    if path is not None and path.exists():
        try:
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        except Exception:
            pass


def cleanup_session(session_id: str) -> bool:
    """Delete all temporary and generated files associated with a session."""
    with _state_lock:
        sess = _sessions.pop(session_id, None)
        if sess is None:
            session_dir = SESSIONS_ROOT_DIR / session_id
            _safe_remove(session_dir)
            return False
        for jid in sess.job_ids:
            _jobs.pop(jid, None)
        session_dir = sess.session_dir
    _safe_remove(session_dir)
    return True


def cleanup_expired_sessions() -> None:
    """Purge stale sessions older than SESSION_TTL_SECONDS."""
    now = time.time()
    expired_ids: list[str] = []
    with _state_lock:
        for sid, sess in _sessions.items():
            if now - sess.last_active_at > SESSION_TTL_SECONDS:
                expired_ids.append(sid)
    for sid in expired_ids:
        cleanup_session(sid)

    if SESSIONS_ROOT_DIR.exists():
        for entry in SESSIONS_ROOT_DIR.iterdir():
            if entry.is_dir():
                try:
                    age = now - entry.stat().st_mtime
                    if age > SESSION_TTL_SECONDS:
                        shutil.rmtree(entry, ignore_errors=True)
                except Exception:
                    pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    SESSIONS_ROOT_DIR.mkdir(parents=True, exist_ok=True)
    cleanup_expired_sessions()
    yield
    # Clean up all active session directories on graceful shutdown
    with _state_lock:
        active_ids = list(_sessions.keys())
    for sid in active_ids:
        cleanup_session(sid)


app = FastAPI(
    title="نظام توليد فيديو ناطق من صورة وعينة صوتية",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _get_session(session_id: str) -> SessionState:
    with _state_lock:
        sess = _sessions.get(session_id)
        if sess is None:
            raise HTTPException(status_code=404, detail="انتهت الجلسة أو لم يتم العثور عليها. يرجى تحديث الصفحة.")
        sess.last_active_at = time.time()
        return sess


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/capabilities")
def capabilities() -> JSONResponse:
    caps = tts_engine.get_capabilities()
    caps["framing_presets"] = [
        {"id": k, "label_ar": v["label_ar"], "size": v["size"]}
        for k, v in FRAMING_PRESETS.items()
    ]
    return JSONResponse(caps)


@app.post("/api/session")
def create_session() -> JSONResponse:
    cleanup_expired_sessions()
    session_id = uuid.uuid4().hex
    session_dir = SESSIONS_ROOT_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    with _state_lock:
        _sessions[session_id] = SessionState(session_id=session_id, session_dir=session_dir)
    return JSONResponse({"session_id": session_id})


@app.post("/api/session/{session_id}/image")
async def upload_and_validate_image(
    session_id: str,
    file: UploadFile = File(...),
    framing_mode: str = Form("smart_portrait"),
) -> JSONResponse:
    sess = _get_session(session_id)
    ext = Path(file.filename or "photo.png").suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
        ext = ".png"

    _safe_remove(sess.raw_image_path)
    _safe_remove(sess.image_path)
    raw_path = sess.session_dir / f"raw_source_{uuid.uuid4().hex[:8]}{ext}"
    framed_path = sess.session_dir / f"framed_{uuid.uuid4().hex[:8]}.png"

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="ملف الصورة فارغ.")
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="حجم الصورة يتجاوز الحد الأقصى (20 ميجابايت).")

    raw_path.write_bytes(content)
    face_result = validate_and_frame_portrait(raw_path, framed_path, framing_mode=framing_mode)

    with _state_lock:
        sess.raw_image_path = raw_path if face_result.valid else None
        sess.image_path = framed_path if face_result.valid else None
        sess.framing_mode = face_result.framing_mode
        sess.face_info = face_result if face_result.valid else None

    if not face_result.valid:
        _safe_remove(raw_path)
        _safe_remove(framed_path)

    payload = face_result.to_dict()
    if face_result.valid:
        payload["preview_url"] = f"/api/session/{session_id}/image-preview?t={int(time.time() * 1000)}"
    return JSONResponse(payload)


class ReframeRequest(BaseModel):
    framing_mode: str = "smart_portrait"


@app.post("/api/session/{session_id}/reframe")
def reframe_session_image(session_id: str, req: ReframeRequest) -> JSONResponse:
    sess = _get_session(session_id)
    if sess.raw_image_path is None or not sess.raw_image_path.exists():
        raise HTTPException(status_code=400, detail="يرجى رفع صورة أولًا قبل تغيير نمط التأطير.")

    new_framed = sess.session_dir / f"framed_{uuid.uuid4().hex[:8]}.png"
    face_result = validate_and_frame_portrait(sess.raw_image_path, new_framed, framing_mode=req.framing_mode)

    if not face_result.valid:
        _safe_remove(new_framed)
        raise HTTPException(status_code=400, detail=face_result.message_ar)

    _safe_remove(sess.image_path)
    with _state_lock:
        sess.image_path = new_framed
        sess.framing_mode = face_result.framing_mode
        sess.face_info = face_result

    payload = face_result.to_dict()
    payload["preview_url"] = f"/api/session/{session_id}/image-preview?t={int(time.time() * 1000)}"
    return JSONResponse(payload)


@app.get("/api/session/{session_id}/image-preview")
def preview_session_image(session_id: str) -> FileResponse:
    sess = _get_session(session_id)
    if not sess.image_path or not sess.image_path.exists():
        raise HTTPException(status_code=404, detail="لا توجد صورة محفوظة في الجلسة.")
    return FileResponse(str(sess.image_path), media_type="image/png")


@app.post("/api/session/{session_id}/audio")
async def upload_and_validate_audio(session_id: str, file: UploadFile = File(...)) -> JSONResponse:
    sess = _get_session(session_id)
    ext = Path(file.filename or "audio.webm").suffix.lower()
    if ext not in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac", ".mp4"}:
        ext = ".webm"

    raw_path = sess.session_dir / f"raw_{uuid.uuid4().hex[:8]}{ext}"
    clean_wav_path = sess.session_dir / "ref_clean.wav"

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="ملف الصوت فارغ.")
    if len(content) > 40 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="حجم الملف الصوتي يتجاوز الحد الأقصى (40 ميجابايت).")

    raw_path.write_bytes(content)
    try:
        audio_result = validate_and_prepare_audio(raw_path, clean_wav_path)
    finally:
        _safe_remove(raw_path)

    with _state_lock:
        sess.audio_wav_path = clean_wav_path if audio_result.valid else None
        sess.audio_info = audio_result if audio_result.valid else None

    if not audio_result.valid:
        _safe_remove(clean_wav_path)

    return JSONResponse(audio_result.to_dict())


@app.get("/api/session/{session_id}/audio-preview")
def preview_session_audio(session_id: str) -> FileResponse:
    sess = _get_session(session_id)
    if not sess.audio_wav_path or not sess.audio_wav_path.exists():
        raise HTTPException(status_code=404, detail="لا توجد عينة صوتية محفوظة في الجلسة.")
    return FileResponse(str(sess.audio_wav_path), media_type="audio/wav")


class DetectLanguageRequest(BaseModel):
    text: str


@app.post("/api/detect-language")
def detect_text_language(req: DetectLanguageRequest) -> JSONResponse:
    lang, conf, ar_cnt, en_cnt = detect_language(req.text)
    return JSONResponse(
        {
            "detected_language": lang,
            "confidence": conf,
            "dir": "rtl" if lang == "ar" else "ltr",
            "arabic_chars": ar_cnt,
            "latin_chars": en_cnt,
        }
    )


class GenerateRequest(BaseModel):
    text: str
    language: str = "ar"
    consent_confirmed: bool = False
    sample_language: str = "auto"
    natural_motion: bool = True


def _run_generation_job(
    job_id: str,
    session_id: str,
    text: str,
    language: str,
    sample_language: str,
    natural_motion: bool,
) -> None:
    def update_job(progress: int, stage_ar: str, **extra: Any) -> None:
        with _state_lock:
            job = _jobs.get(job_id)
            if job is None:
                return
            job.progress = progress
            job.stage_ar = stage_ar
            for k, v in extra.items():
                setattr(job, k, v)

    sess = _sessions.get(session_id)
    if sess is None or sess.image_path is None or sess.face_info is None or sess.audio_wav_path is None:
        update_job(0, "فشلت المعالجة.", status="failed", error_ar="بيانات الجلسة غير مكتملة.")
        return

    tts_24k_path = sess.session_dir / f"tts_24k_{job_id[:8]}.wav"
    tts_16k_path = sess.session_dir / f"tts_16k_{job_id[:8]}.wav"
    silent_mp4_path = sess.session_dir / f"silent_{job_id[:8]}.mp4"
    output_mp4_path = sess.session_dir / f"talking_{job_id[:8]}.mp4"

    try:
        update_job(5, "جارٍ تجهيز النص وتحليل اللغة...", status="running")
        analysis = analyze_and_normalize(text, selected_language=language)
        normalized_text = analysis.normalized_text
        if not normalized_text:
            raise ValueError("النص المطلوب فارغ بعد المعالجة.")

        # Determine if TTS is cross-lingual (e.g., Arabic reference sample -> English output or vice versa)
        cross_lingual = sample_language in ("ar", "en") and sample_language != language

        update_job(15, "جارٍ تجهيز نموذج الصوت...")
        tts_engine.ensure_loaded()

        update_job(25, "جارٍ توليد الصوت بخصائص صوت المتحدث...")
        audio_duration = tts_engine.synthesize(
            text=normalized_text,
            language_id=language,
            reference_wav_path=sess.audio_wav_path,
            output_wav_24k_path=tts_24k_path,
            output_wav_16k_path=tts_16k_path,
            cross_lingual=cross_lingual,
        )

        update_job(52, "اكتمل توليد الصوت، جارٍ تجهيز مزامنة الشفاه...")
        lipsync_engine.ensure_loaded()

        update_job(55, "جارٍ مزامنة الشفاه وتحريك الملامح...")
        final_duration = lipsync_engine.render_talking_video(
            image_path=sess.image_path,
            face_info=sess.face_info,
            audio_24k_path=tts_24k_path,
            audio_16k_path=tts_16k_path,
            output_mp4_path=output_mp4_path,
            temp_silent_mp4_path=silent_mp4_path,
            natural_motion=natural_motion,
            progress_cb=lambda pct, msg: update_job(pct, msg),
        )

        # Clean up previous generated video in session so disk stays minimal while keeping image & ref audio
        for prev_mp4 in sess.session_dir.glob("talking_*.mp4"):
            if prev_mp4 != output_mp4_path:
                _safe_remove(prev_mp4)

        update_job(
            100,
            "اكتمل إنشاء الفيديو بنجاح.",
            status="completed",
            video_path=output_mp4_path,
            duration_sec=round(final_duration, 2),
            normalized_text=normalized_text,
        )
    except Exception as exc:
        logger.exception("Generation job %s failed", job_id)
        update_job(
            0,
            "تعذّر إكمال توليد الفيديو.",
            status="failed",
            error_ar=f"تعذّر إكمال التوليد: {exc}",
        )
        _safe_remove(output_mp4_path)
    finally:
        # Always remove intermediate audio/silent video artifacts immediately
        _safe_remove(tts_24k_path)
        _safe_remove(tts_16k_path)
        _safe_remove(silent_mp4_path)


@app.post("/api/session/{session_id}/generate")
def start_generation(session_id: str, req: GenerateRequest) -> JSONResponse:
    sess = _get_session(session_id)

    if not req.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="يجب تأكيد امتلاكك الإذن لاستخدام الصورة والعينة الصوتية معًا قبل بدء التوليد.",
        )
    if sess.image_path is None or sess.face_info is None or not sess.face_info.valid:
        raise HTTPException(
            status_code=400,
            detail="يرجى أولًا اختيار صورة صالحة تحتوي على وجه واحد واضح وفم محدد بدقة.",
        )
    if sess.audio_wav_path is None or sess.audio_info is None or not sess.audio_info.valid:
        raise HTTPException(
            status_code=400,
            detail="يرجى أولًا إضافة عينة صوتية واضحة غير صامتة.",
        )

    clean_text = (req.text or "").strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="يرجى كتابة النص الذي تريد أن تقوله الشخصية.")
    if len(clean_text) > MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"النص طويل جدًا؛ الحد الأقصى المسموح به في المقطع الواحد هو {MAX_TEXT_LENGTH} حرفًا.",
        )

    lang = req.language.lower().strip()
    if lang not in ("ar", "en"):
        raise HTTPException(status_code=400, detail="الإصدار الأول يدعم العربية (ar) والإنجليزية (en) فقط.")

    job_id = uuid.uuid4().hex
    job = JobState(job_id=job_id, session_id=session_id, language=lang)
    with _state_lock:
        _jobs[job_id] = job
        sess.job_ids.append(job_id)

    worker = threading.Thread(
        target=_run_generation_job,
        args=(job_id, session_id, clean_text, lang, req.sample_language, req.natural_motion),
        daemon=True,
    )
    worker.start()

    return JSONResponse({"job_id": job_id, "status": "queued"})


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str) -> JSONResponse:
    with _state_lock:
        job = _jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="لم يتم العثور على مهمة التوليد.")
        payload = {
            "job_id": job.job_id,
            "status": job.status,
            "progress": job.progress,
            "stage_ar": job.stage_ar,
            "error_ar": job.error_ar,
            "duration_sec": job.duration_sec,
            "language": job.language,
            "normalized_text": job.normalized_text,
            "video_url": f"/api/jobs/{job.job_id}/video" if job.status == "completed" and job.video_path else None,
        }
    return JSONResponse(payload)


@app.get("/api/jobs/{job_id}/video")
def get_job_video(job_id: str, download: int = Query(default=0)) -> FileResponse:
    with _state_lock:
        job = _jobs.get(job_id)
        if job is None or job.video_path is None or not job.video_path.exists():
            raise HTTPException(status_code=404, detail="ملف الفيديو غير متاح أو تم حذفه.")
        video_path = job.video_path

    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="talking_video_{job_id[:8]}.mp4"'
    return FileResponse(str(video_path), media_type="video/mp4", headers=headers)


@app.post("/api/session/{session_id}/cleanup")
@app.delete("/api/session/{session_id}")
def cleanup_session_endpoint(session_id: str) -> JSONResponse:
    removed = cleanup_session(session_id)
    return JSONResponse({"cleaned": True, "existed": removed})


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="127.0.0.1", port=port, reload=False)
