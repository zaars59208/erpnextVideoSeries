# Installation (development machine)

Your machine is only used to edit code and content, run fast tests and review output.
**No rendering happens locally.**

## Prerequisites

| Tool | Version | Check |
|---|---|---|
| Git | any recent | `git --version` |
| Python | 3.12 or newer | `py -3.13 --version` (Windows) / `python3 --version` |
| Node.js | 22.18 or newer (24 recommended) | `node --version` |
| GitHub CLI (optional) | latest | `gh --version`, install from https://cli.github.com |

FFmpeg is **not** required locally. CI installs it. If FFmpeg happens to be on your PATH, one
tiny integration test (a 1-second 320×180 clip) also runs locally. Otherwise that test is skipped.

## Setup

```bash
git clone <your-repo-url> erpnext-urdu && cd erpnext-urdu

# Python pipeline
py -3.13 -m venv .venv                 # macOS/Linux: python3 -m venv .venv
.venv/Scripts/activate                 # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest

# Video engine (type-checking and Remotion Studio only)
cd video
npm ci
npm run typecheck && npm test
```

## Configuration

Copy `.env.example` to `.env` only if you need to run a stage locally (most stages run in Actions).
`.env` is git-ignored. Production secrets live in GitHub Secrets (see [DEPLOYMENT.md](DEPLOYMENT.md)).

## Optional: Remotion Studio

`npm run studio` opens an interactive browser preview for designing scenes. It plays compositions
in your browser but does not export video. Exports always happen in Actions.
