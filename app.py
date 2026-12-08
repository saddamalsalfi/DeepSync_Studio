"""FastAPI web application for Arabic/English talking-head video generation."""

from __future__ import annotations

import logging
import os
import secrets
import shutil
import threading
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import (
    API_KEY,
    APP_VERSION,
    CHATTERBOX_MODEL_DIR,
    CHATTERBOX_REQUIRED_FILES,
    FACE_DETECTOR_PATH,
    FACE_LANDMARKS_PATH,
    FRAMING_PRESETS,
    MAX_CONCURRENT_JOBS,
    MAX_TEXT_LENGTH,
    RATE_LIMIT_PER_MINUTE,
    SESSION_TTL_SECONDS,
    SESSIONS_ROOT_DIR,
    STATIC_DIR,
    WAV2LIP_MODEL_PATH,
)
from services.audio_validator import validate_and_prepare_audio
from services.face_validator import validate_and_frame_portrait
from services.lipsync_engine import JobCancelledError, lipsync_engine
from services.state_store import JobState, JobStore, SessionState, SessionStore
from services.text_processor import analyze_and_normalize, detect_language
from services.tts_engine import tts_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("talkface")


session_store = SessionStore()
job_store = JobStore()
_job_slots = threading.BoundedSemaphore(MAX_CONCURRENT_JOBS)


class RateLimiter:
    """Thread-safe sliding-window rate limiter keyed by client identifier."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and now - q[0] > self.window_seconds:
                q.popleft()
            if len(q) >= self.max_requests:
                return False
            q.append(now)
            return True


_rate_limiter = RateLimiter(RATE_LIMIT_PER_MINUTE, 60.0)


def _safe_remove(path: Path | None) -> None:
    if path is not None and path.exists():
        try:
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        except Exception:
            pass


async def _read_upload_capped(file: UploadFile, limit_bytes: int, label: str) -> bytes:
    """Read an upload stream in chunks, aborting early (413) if it exceeds `limit_bytes`."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit_bytes:
            raise HTTPException(status_code=413, detail=f"حجم {label} يتجاوز الحد الأقصى المسموح به.")
        chunks.append(chunk)
    return b"".join(chunks)


def cleanup_session(session_id: str) -> bool:
    """Delete all temporary and generated files associated with a session."""
    sess = session_store.pop(session_id)
    if sess is None:
        _safe_remove(SESSIONS_ROOT_DIR / session_id)
        return False
    for jid in sess.job_ids:
        job_store.pop(jid)
    _safe_remove(sess.session_dir)
    return True


def cleanup_expired_sessions() -> None:
    """Purge stale sessions older than SESSION_TTL_SECONDS."""
    now = time.time()
    expired_ids = [
        sid
        for sid, sess in session_store.snapshot().items()
        if now - sess.last_active_at > SESSION_TTL_SECONDS
    ]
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
    active_ids = list(session_store.snapshot().keys())
    for sid in active_ids:
        cleanup_session(sid)


app = FastAPI(
    title="DeepSync Studio",
    description=(
        "نظام توليد فيديو ناطق بالعربية أو الإنجليزية من صورة شخصية وعينة صوتية، "
        "يعمل محليًا بالكامل مع مزامنة دقيقة للشفاه واستنساخ الصوت. "
        "Local, bilingual talking-head and voice-cloning API."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
    contact={
        "name": "Saddam Al-Slfi",
        "email": "saddamalsalfi@qau.edu.ye",
        "url": "https://github.com/saddamalsalfi/DeepSync_Studio",
    },
    license_info={"name": "MIT"},
    openapi_tags=[
        {"name": "System", "description": "Health, readiness, and capabilities."},
        {"name": "Session", "description": "Ephemeral session lifecycle and media uploads."},
        {"name": "Jobs", "description": "Generation job lifecycle, status, and output."},
    ],
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(self), microphone=(self)",
}


def _is_authorized(request: Request, api_key: str) -> bool:
    supplied = request.headers.get("X-API-Key") or request.query_params.get("api_key") or ""
    return secrets.compare_digest(supplied, api_key)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    started = time.perf_counter()

    response: Response | None = None
    if request.url.path.startswith("/api/"):
        client_ip = request.client.host if request.client else "unknown"
        if RATE_LIMIT_PER_MINUTE > 0 and not _rate_limiter.allow(client_ip):
            response = JSONResponse(
                {"detail": "تم تجاوز الحد الأقصى للطلبات. يرجى المحاولة لاحقًا."},
                status_code=429,
            )
        elif API_KEY and not _is_authorized(request, API_KEY):
            response = JSONResponse(
                {"detail": "مفتاح API غير صالح أو مفقود."},
                status_code=401,
            )

    if response is None:
        response = await call_next(request)

    response.headers["X-Request-ID"] = request_id
    for header, value in _SECURITY_HEADERS.items():
        response.headers[header] = value
    logger.info(
        "request %s method=%s path=%s status=%s duration_ms=%s",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        round((time.perf_counter() - started) * 1000.0, 1),
    )
    return response


def _collect_missing_models() -> list[str]:
    """Return names of AI model weights that are not yet present on disk."""
    missing: list[str] = []
    for name, path, min_size in (
        ("face_detection_yunet", FACE_DETECTOR_PATH, 50_000),
        ("face_landmarks", FACE_LANDMARKS_PATH, 1_000_000),
        ("wav2lip_gan", WAV2LIP_MODEL_PATH, 10_000_000),
    ):
        if not path.exists() or path.stat().st_size < min_size:
            missing.append(name)
    for filename in CHATTERBOX_REQUIRED_FILES:
        if not (CHATTERBOX_MODEL_DIR / filename).exists():
            missing.append(f"chatterbox/{filename}")
    return missing


@app.get("/health", tags=["System"])
def health() -> JSONResponse:
    """Liveness probe for monitoring and load balancers."""
    return JSONResponse({"status": "ok", "version": APP_VERSION})


@app.get("/ready", tags=["System"])
def readiness() -> JSONResponse:
    """Readiness probe: verify all required model weights are present on disk."""
    missing = _collect_missing_models()
    if missing:
        return JSONResponse({"status": "not_ready", "missing_models": missing}, status_code=503)
    return JSONResponse({"status": "ready", "models": "ok"})


def _get_session(session_id: str) -> SessionState:
    sess = session_store.touch(session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="انتهت الجلسة أو لم يتم العثور عليها. يرجى تحديث الصفحة.")
    return sess


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/capabilities", tags=["System"])
def capabilities() -> JSONResponse:
    caps = tts_engine.get_capabilities()
    caps["framing_presets"] = [
        {"id": k, "label_ar": v["label_ar"], "size": v["size"]}
        for k, v in FRAMING_PRESETS.items()
    ]
    return JSONResponse(caps)


@app.post("/api/session", tags=["Session"])
def create_session() -> JSONResponse:
    cleanup_expired_sessions()
    session_id = uuid.uuid4().hex
    session_dir = SESSIONS_ROOT_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    session_store.create(SessionState(session_id=session_id, session_dir=session_dir))
    return JSONResponse({"session_id": session_id})


@app.post("/api/session/{session_id}/image", tags=["Session"])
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

    content = await _read_upload_capped(file, 20 * 1024 * 1024, "الصورة")
    if not content:
        raise HTTPException(status_code=400, detail="ملف الصورة فارغ.")

    raw_path.write_bytes(content)
    face_result = validate_and_frame_portrait(raw_path, framed_path, framing_mode=framing_mode)

    session_store.update(
        session_id,
        raw_image_path=raw_path if face_result.valid else None,
        image_path=framed_path if face_result.valid else None,
        framing_mode=face_result.framing_mode,
        face_info=face_result if face_result.valid else None,
    )

    if not face_result.valid:
        _safe_remove(raw_path)
        _safe_remove(framed_path)

    payload = face_result.to_dict()
    if face_result.valid:
        payload["preview_url"] = f"/api/session/{session_id}/image-preview?t={int(time.time() * 1000)}"
    return JSONResponse(payload)


class ReframeRequest(BaseModel):
    framing_mode: str = "smart_portrait"


@app.post("/api/session/{session_id}/reframe", tags=["Session"])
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
    session_store.update(
        session_id,
        image_path=new_framed,
        framing_mode=face_result.framing_mode,
        face_info=face_result,
    )

    payload = face_result.to_dict()
    payload["preview_url"] = f"/api/session/{session_id}/image-preview?t={int(time.time() * 1000)}"
    return JSONResponse(payload)


@app.get("/api/session/{session_id}/image-preview", tags=["Session"])
def preview_session_image(session_id: str) -> FileResponse:
    sess = _get_session(session_id)
    if not sess.image_path or not sess.image_path.exists():
        raise HTTPException(status_code=404, detail="لا توجد صورة محفوظة في الجلسة.")
    return FileResponse(str(sess.image_path), media_type="image/png")


@app.post("/api/session/{session_id}/audio", tags=["Session"])
async def upload_and_validate_audio(session_id: str, file: UploadFile = File(...)) -> JSONResponse:
    sess = _get_session(session_id)
    ext = Path(file.filename or "audio.webm").suffix.lower()
    if ext not in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac", ".mp4"}:
        ext = ".webm"

    raw_path = sess.session_dir / f"raw_{uuid.uuid4().hex[:8]}{ext}"
    clean_wav_path = sess.session_dir / "ref_clean.wav"

    content = await _read_upload_capped(file, 40 * 1024 * 1024, "الملف الصوتي")
    if not content:
        raise HTTPException(status_code=400, detail="ملف الصوت فارغ.")

    raw_path.write_bytes(content)
    try:
        audio_result = validate_and_prepare_audio(raw_path, clean_wav_path)
    finally:
        _safe_remove(raw_path)

    session_store.update(
        session_id,
        audio_wav_path=clean_wav_path if audio_result.valid else None,
        audio_info=audio_result if audio_result.valid else None,
    )

    if not audio_result.valid:
        _safe_remove(clean_wav_path)

    return JSONResponse(audio_result.to_dict())


@app.get("/api/session/{session_id}/audio-preview", tags=["Session"])
def preview_session_audio(session_id: str) -> FileResponse:
    sess = _get_session(session_id)
    if not sess.audio_wav_path or not sess.audio_wav_path.exists():
        raise HTTPException(status_code=404, detail="لا توجد عينة صوتية محفوظة في الجلسة.")
    return FileResponse(str(sess.audio_wav_path), media_type="audio/wav")


class DetectLanguageRequest(BaseModel):
    text: str


@app.post("/api/detect-language", tags=["System"])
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
    """Wrapper that guarantees the concurrency slot is always released."""
    try:
        _run_generation_job_impl(job_id, session_id, text, language, sample_language, natural_motion)
    finally:
        _job_slots.release()


def _run_generation_job_impl(
    job_id: str,
    session_id: str,
    text: str,
    language: str,
    sample_language: str,
    natural_motion: bool,
) -> None:
    def update_job(progress: int, stage_ar: str, **extra: Any) -> None:
        job_store.update(job_id, progress=progress, stage_ar=stage_ar, **extra)

    def check_cancelled() -> None:
        job = job_store.get(job_id)
        if job is not None and job.cancel_event.is_set():
            raise JobCancelledError("تم إلغاء مهمة التوليد.")

    sess = session_store.get(session_id)
    if sess is None or sess.image_path is None or sess.face_info is None or sess.audio_wav_path is None:
        update_job(0, "فشلت المعالجة.", status="failed", error_ar="بيانات الجلسة غير مكتملة.")
        return

    job = job_store.get(job_id)
    cancel_event = job.cancel_event if job is not None else None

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
        check_cancelled()

        # Determine if TTS is cross-lingual (e.g., Arabic reference sample -> English output or vice versa)
        cross_lingual = sample_language in ("ar", "en") and sample_language != language

        update_job(15, "جارٍ تجهيز نموذج الصوت...")
        tts_engine.ensure_loaded()

        update_job(25, "جارٍ توليد الصوت بخصائص صوت المتحدث...")
        tts_engine.synthesize(
            text=normalized_text,
            language_id=language,
            reference_wav_path=sess.audio_wav_path,
            output_wav_24k_path=tts_24k_path,
            output_wav_16k_path=tts_16k_path,
            cross_lingual=cross_lingual,
        )
        check_cancelled()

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
            cancel_event=cancel_event,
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
    except JobCancelledError:
        logger.info("Generation job %s cancelled", job_id)
        update_job(0, "تم إلغاء المهمة.", status="cancelled", error_ar="تم إلغاء مهمة التوليد.")
        _safe_remove(output_mp4_path)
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


@app.post("/api/session/{session_id}/generate", tags=["Jobs"])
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

    if not _job_slots.acquire(blocking=False):
        raise HTTPException(
            status_code=429,
            detail="جميع موارد المعالجة مشغولة حاليًا. يرجى الانتظار حتى اكتمال المهمة الحالية ثم المحاولة مجددًا.",
        )

    job_id = uuid.uuid4().hex
    job = JobState(job_id=job_id, session_id=session_id, language=lang)
    job_store.add(job)
    session_store.add_job_id(session_id, job_id)

    try:
        worker = threading.Thread(
            target=_run_generation_job,
            args=(job_id, session_id, clean_text, lang, req.sample_language, req.natural_motion),
            daemon=True,
        )
        worker.start()
    except Exception:
        _job_slots.release()
        job_store.pop(job_id)
        raise

    return JSONResponse({"job_id": job_id, "status": "queued"})


@app.get("/api/jobs/{job_id}", tags=["Jobs"])
def get_job_status(job_id: str) -> JSONResponse:
    job = job_store.get(job_id)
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


@app.get("/api/jobs/{job_id}/video", tags=["Jobs"])
def get_job_video(job_id: str, download: int = Query(default=0)) -> FileResponse:
    job = job_store.get(job_id)
    if job is None or job.video_path is None or not job.video_path.exists():
        raise HTTPException(status_code=404, detail="ملف الفيديو غير متاح أو تم حذفه.")
    video_path = job.video_path

    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="talking_video_{job_id[:8]}.mp4"'
    return FileResponse(str(video_path), media_type="video/mp4", headers=headers)


@app.post("/api/jobs/{job_id}/cancel", tags=["Jobs"])
def cancel_job(job_id: str) -> JSONResponse:
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="لم يتم العثور على مهمة التوليد.")
    if job.status in ("completed", "failed", "cancelled"):
        return JSONResponse({"cancelled": False, "status": job.status})
    job.cancel_event.set()
    if job.status == "queued":
        job_store.update(job_id, status="cancelled", error_ar="تم إلغاء المهمة قبل بدء المعالجة.")
        return JSONResponse({"cancelled": True, "status": "cancelled"})
    return JSONResponse({"cancelled": True, "status": job.status})


@app.post("/api/session/{session_id}/cleanup", tags=["Session"])
@app.delete("/api/session/{session_id}", tags=["Session"])
def cleanup_session_endpoint(session_id: str) -> JSONResponse:
    removed = cleanup_session(session_id)
    return JSONResponse({"cleaned": True, "existed": removed})


def main() -> None:
    """Run the application server (`python app.py` or the ``deepsync-studio`` console script)."""
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="127.0.0.1", port=port, reload=False)


if __name__ == "__main__":
    main()
