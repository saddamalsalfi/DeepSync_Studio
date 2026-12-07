# Contributing to DeepSync Studio

Thank you for your interest in contributing to **DeepSync Studio**!

## Development Setup

1. Clone the repository and create a Python `3.10–3.12` virtual environment:
   ```powershell
   uv venv .venv --python 3.12
   .\.venv\Scripts\Activate.ps1
   uv pip install -r requirements.txt
   ```
2. Run the self-contained unit and API tests before making changes:
   ```powershell
   python tests/test_api_and_modules.py
   ```
3. If you have local models and test fixtures available, also run:
   ```powershell
   python tests/test_lipsync_smoke.py
   python tests/test_acceptance_e2e.py
   ```

## Guidelines

- Keep changes focused and preserve existing API contracts.
- Never commit model weights (`Models/`, `*.onnx`, `*.pt`, `*.safetensors`), generated media (`*.mp4`, `*.wav`), or secrets (`.env`).
- Update `README.md`, `README-AR.md`, and `CHANGELOG.md` (`[Unreleased]`) when adding features or changing configuration.
- Respect the project's responsible AI safeguards (explicit consent requirement and AI-generated watermark).
