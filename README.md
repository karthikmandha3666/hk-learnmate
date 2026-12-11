# HK LearnMate

**Your AI-powered learning companion.**

HK LearnMate is a local-first Python desktop application built with CustomTkinter and SQLite to guide structured AI Engineering and Agentic AI learning from the official 16-module FLM syllabus.

> **Current Status:** Phase 5 Complete — Foundation, SQLite Migrations (`001`–`004`), Official 16-Module FLM Curriculum Engine (`39` topics, `29` independent exercises), Local AI Tutor (Ollama `qwen2.5:1.5b` / `gemma3:1b` streaming + chat history), Smart Notes & Markdown Export, Video Learning (YouTube discovery, transcripts & AI summaries), Quizzes & Assessments, Learning Analytics, and High-DPI Desktop UI.

---

## Project Structure

```text
HK LearnMate/
├── main.py                     # Application entry point (config, logging, DB, UI)
├── pyproject.toml              # Package metadata & pytest configuration
├── requirements.txt            # Runtime dependencies
├── requirements-dev.txt        # Development & test dependencies
├── .env.example                # Environment variable template (non-secret)
├── data/curriculum/
│   └── flm_syllabus.json       # Verified 16-module FLM curriculum data
├── docs/reference/             # Official FLM syllabus PDF source
├── src/learnmate/
│   ├── config.py               # Central environment & default configuration
│   ├── logging_setup.py        # Console + rotating file logging with redaction
│   ├── core/                   # Domain models & exceptions
│   ├── db/                     # SQLite connection manager, migrations, seed & repos
│   ├── services/               # Curriculum, progress, AI tutor, notes, video & quiz services
│   ├── integrations/           # Local Ollama streaming client & YouTube discovery/transcripts
│   └── ui/                     # CustomTkinter desktop shell, components, views & windowing
└── tests/
    ├── unit/                   # Config, logging, PDF, Markdown, windowing, Ollama & YouTube tests
    ├── integration/            # DB, migrations, curriculum, tutor, notes, video & quiz tests
    └── ui/                     # Desktop UI navigation, resizing & error-handling tests
```

---

## Setup Instructions on a New Windows Computer (PowerShell)

### 1. Install Git
Install Git for Windows using `winget` or from https://git-scm.com/download/win:
```powershell
winget install --id Git.Git --exact --source winget
```
Verify in a new PowerShell window:
```powershell
git --version
```

### 2. Install Python 3.12
Install Python 3.12 (64-bit, including Tcl/Tk and the `py` launcher) using `winget` or from https://www.python.org/downloads/windows/:
```powershell
winget install --id Python.Python.3.12 --exact --source winget
```
Verify in a new PowerShell window:
```powershell
py -3.12 --version
```

### 3. Clone the GitHub Repository
```powershell
git clone https://github.com/karthikmandha3666/hk-learnmate.git
cd hk-learnmate
```

### 4. Create and Activate `.venv`
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks `Activate.ps1`, either run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or invoke `.\.venv\Scripts\python.exe` directly without activating.)*

### 5. Install Application and Development Dependencies
```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements-dev.txt
.\.venv\Scripts\pip.exe install -e .
```

### 6. Configure Environment Variables (Optional)
Safe defaults work out of the box without a `.env` file. To customize settings locally:
```powershell
Copy-Item .env.example .env
```
Available variables in `.env`:
- `LEARNMATE_ENV` (`development` by default)
- `LEARNMATE_DB_PATH` (`data/learnmate.db` by default)
- `LEARNMATE_LOG_LEVEL` (`INFO` by default; `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`)
- `LEARNMATE_LOG_DIR` (`logs` by default)
- `LEARNMATE_OLLAMA_BASE_URL` (`http://localhost:11434` by default)
- `LEARNMATE_OLLAMA_MODEL` (`qwen2.5:1.5b` by default)
- `LEARNMATE_OLLAMA_NUM_CTX` (`2048` by default)
- `LEARNMATE_OLLAMA_NUM_PREDICT` (`512` by default)
- `LEARNMATE_OLLAMA_TEMPERATURE` (`0.3` by default)

Never commit `.env` or place secrets/API keys in tracked files.

### 7. Initialise the Database
Run the headless check to create `data/learnmate.db`, apply migrations `001`–`004`, verify the FLM PDF, and seed all 16 modules, 39 topics, and 29 independent exercises:
```powershell
.\.venv\Scripts\python.exe main.py --check
```

### 8. Optional Local AI Setup (Ollama)
To use the **AI Tutor**, AI note synthesis, video summaries, and AI quiz generation locally:
1. Install Ollama for Windows (`winget install -e --id Ollama.Ollama`).
2. Pull the recommended lightweight model (`qwen2.5:1.5b`, or `gemma3:1b` as a smaller fallback):
   ```powershell
   ollama pull qwen2.5:1.5b
   ```
   *(You can also set `OLLAMA_MODELS=E:\OllamaModels` in Windows Environment Variables if you want models stored outside `C:`.)*

### 9. Launch the Application
```powershell
.\.venv\Scripts\python.exe main.py
```

### 10. Run Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v --cov=learnmate --cov-report=term-missing
```

---

## Backing Up and Restoring Learning Progress

Your study progress, personal exercise notes, AI Tutor chat history, Smart Notes, saved video resources, quiz attempts, and preferences are stored locally in `data/learnmate.db` (which is excluded from Git by `.gitignore`).

- **Backup:**
  1. Close **HK LearnMate** completely so SQLite flushes its WAL journal (`learnmate.db-wal`).
  2. Copy `data\learnmate.db` (and `data\learnmate.db-wal` / `data\learnmate.db-shm` if still present) to a safe backup folder or cloud drive.
- **Restore on another Windows PC:**
  1. Complete Setup Steps 1–7 above (or clone and set up `.venv`).
  2. Ensure HK LearnMate is closed.
  3. Copy your backed-up `learnmate.db` into `data\learnmate.db` (removing any stale `-wal`/`-shm` files if restoring an older snapshot).
  4. Run `.\.venv\Scripts\python.exe main.py --check` to verify schema migrations and curriculum consistency, then launch with `.\.venv\Scripts\python.exe main.py`.

---

## Troubleshooting

- **`py -3.12` says "No suitable Python runtime found":** Close and reopen PowerShell after installing Python 3.12, or run `"$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv`.
- **PowerShell `Activate.ps1` execution policy error:** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or skip activation and use `.\.venv\Scripts\python.exe ...` directly.
- **`ModuleNotFoundError: No module named 'learnmate'`:** Ensure you installed the package in editable mode (`.\.venv\Scripts\pip.exe install -e .`) or run commands from the repository root.
- **`Can't find a usable tk.tcl` when launching GUI:** Reinstall Python 3.12 with the **tcl/tk and IDLE** component checked in the Windows installer, then recreate `.venv`.
- **Database locked error:** Make sure no other instance of HK LearnMate or DB Browser for SQLite has an open write lock on `data/learnmate.db`.
