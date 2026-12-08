"""Thread-safe in-memory session and job stores.

The small ``SessionStore`` / ``JobStore`` interfaces are intentionally minimal so a
distributed backend (for example, Redis or Postgres) can implement the same protocol
for horizontal scaling without changing ``app.py``.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from services.audio_validator import AudioValidationResult
from services.face_validator import FaceValidationResult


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
    status: str = "queued"  # queued | running | completed | failed | cancelled
    progress: int = 0
    stage_ar: str = "في انتظار بدء المعالجة..."
    error_ar: str | None = None
    video_path: Path | None = None
    duration_sec: float | None = None
    language: str = "ar"
    normalized_text: str = ""
    created_at: float = field(default_factory=time.time)
    cancel_event: threading.Event = field(default_factory=threading.Event)


class SessionStore:
    """Thread-safe in-memory registry of active sessions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, SessionState] = {}

    def create(self, session: SessionState) -> None:
        with self._lock:
            self._sessions[session.session_id] = session

    def get(self, session_id: str) -> SessionState | None:
        with self._lock:
            return self._sessions.get(session_id)

    def touch(self, session_id: str) -> SessionState | None:
        """Return the session and bump its last-active timestamp."""
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is not None:
                sess.last_active_at = time.time()
            return sess

    def update(self, session_id: str, **fields: Any) -> None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is None:
                return
            for key, value in fields.items():
                setattr(sess, key, value)

    def add_job_id(self, session_id: str, job_id: str) -> None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is not None:
                sess.job_ids.append(job_id)

    def pop(self, session_id: str) -> SessionState | None:
        with self._lock:
            return self._sessions.pop(session_id, None)

    def snapshot(self) -> dict[str, SessionState]:
        with self._lock:
            return dict(self._sessions)


class JobStore:
    """Thread-safe in-memory registry of generation jobs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, JobState] = {}

    def add(self, job: JobState) -> None:
        with self._lock:
            self._jobs[job.job_id] = job

    def get(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job_id: str, **fields: Any) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            for key, value in fields.items():
                setattr(job, key, value)

    def pop(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.pop(job_id, None)
