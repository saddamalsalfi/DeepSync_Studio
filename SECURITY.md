# Security & Privacy Policy

## Privacy Architecture

- **100% Local Processing:** All face detection, landmark analysis, voice cloning, and lip-sync synthesis run locally on the host machine. No user images, audio clips, or generated videos are transmitted to external APIs.
- **Ephemeral Sessions:** Uploaded images, reference audio, and generated videos are stored only in temporary session directories and are automatically deleted on explicit session cleanup, page unload (`pagehide`), or after `SESSION_TTL_SECONDS` (`3600` seconds).
- **Responsible AI:** Generation requires explicit user consent confirmation, and every exported `MP4` includes a visible AI-generated watermark.

## Deployment Hardening

When exposing DeepSync Studio beyond `localhost` (for example, on a server or in a container):

- Bind to a trusted interface and terminate TLS via a reverse proxy (HTTPS).
- Set `TALKFACE_API_KEY` to protect the `/api/*` surface; clients must then send `X-API-Key`.
- Tune `TALKFACE_MAX_CONCURRENT_JOBS` and `TALKFACE_RATE_LIMIT_PER_MINUTE` to bound resource usage and request volume.
- Baseline security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`) are added automatically.

## Reporting a Vulnerability

If you discover a security or privacy vulnerability, please report it privately to the repository maintainer via GitHub Security Advisories or direct contact rather than opening a public issue with exploit details.
