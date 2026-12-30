# PROOFLY — AI-Powered Document Authenticity & Verification Platform

> **“Trust What You See. Verify What You Receive.”**

PROOFLY is a full-stack web application built with **React + Vite + Tailwind CSS + Framer Motion** and **Python + FastAPI + SQLAlchemy + OpenCV + ReportLab**. It inspects PDFs, Word documents, images, identity proofs, and academic marks cards using real, deterministic forensic techniques and transparent evidence reports.

---

## Key Features

- **Luxury Silver & Refined Lavender UI** with Light (`Luxury Silver`) and Dark (`Obsidian Titanium`) themes, glassmorphism, micro-animations, and scanning beams.
- **Real Forensic Engine (No Fake Random Scores)**
  - **Metadata & Provenance**: EXIF tags, PNG generation chunks (`parameters`, `workflow`), C2PA `trainedAlgorithmicMedia` flags, PDF incremental revisions (`%%EOF`), timestamp inversions, DOCX `core.xml` / `app.xml`.
  - **Image Forensics (OpenCV + Pillow)**: Error Level Analysis (ELA) heatmap generation, outlier block bounding boxes, noise residual variance map, 2D FFT spectral ratio.
  - **PDF & DOCX Structural Analysis**: Font diversity/mixing, microscopic hidden text detection, overlay annotations, embedded signature field detection.
  - **Statistical AI-Text Heuristics**: Sentence burstiness CV, lexical diversity (TTR), repeated n-gram ratio, LLM phrasing density.
- **Identity Proof Verification (Consent-Gated)**
  - Supports **Aadhaar** (real Verhoeff checksum), **PAN** (structure + entity code), **Driving Licence**, **Voter ID (EPIC)**, **Passport** (real ICAO 9303 MRZ check digits), and Other.
  - Automatically masks sensitive ID numbers (`XXXX-XXXX-4821`).
  - Explicitly displays **Demo / Local Structural Mode** when no authorised government API (e.g., DigiLocker) is connected — never fakes official verification.
- **Academic Marks Card & Certificate Verification**
  - Extracts student name, USN/registration number, institution, semester, SGPA/CGPA, subjects, and marks.
  - Performs **arithmetic cross-checking** (sum of extracted subject marks vs declared total).
- **Compact Result Cards**: Clear **GREEN / RED / YELLOW / GREY** classifications with confidence score, AI signal, official status, evidence, and **View Detailed Report**.
- **Detailed Reports & PDF Export**: Inline preview, ELA/noise overlays, breakdown scores, metadata table, recommendations, limitations disclaimer, and **downloadable branded PDF reports** (ReportLab).
- **Full Authentication & Privacy**: Register, login, logout (bcrypt + JWT), profile settings, auto-delete retention days, manual permanent deletion.

---

## Project Structure

```text
Proofly/
├── .vscode/                   # One-click Tasks & Debug configs for VS Code
├── start-dev.bat              # Windows CMD launcher (backend + frontend)
├── start-dev.ps1              # Windows PowerShell launcher
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   └── app/
│       ├── main.py            # FastAPI entrypoint
│       ├── core/              # config.py, database.py (SQLite/PostgreSQL), security.py
│       ├── models/            # SQLAlchemy User & VerificationRecord models
│       ├── schemas/           # Pydantic v2 schemas
│       ├── api/               # auth.py, analyze.py, history.py, system.py
│       └── services/          # file_storage, metadata, ocr, text_ai_detector,
│                              # image_forensics, doc_analyzer, id_verifier,
│                              # academic_verifier, analysis_engine, pdf_report
└── frontend/
    ├── .env.example
    ├── package.json
    ├── vite.config.js         # Proxies /api -> http://127.0.0.1:8000
    └── src/
        ├── context/           # AuthContext, ThemeContext
        ├── services/          # api.js (Axios + JWT + PDF/blob helpers)
        ├── components/        # Layout, BrandLogo, FileUploader, ResultCard,
        │                      # StatCard, StatusBadge, ScanningOverlay
        └── pages/             # Landing, Auth, Dashboard, Analyze, IdVerify,
                               # AcademicVerify, ImageDetect, History, Report, Settings
```

---

## Running Locally in Visual Studio Code (Windows)

### Prerequisites
- **Python 3.10+** (check *"Add Python to PATH"* during install)
- **Node.js 18+ LTS** (includes `npm`)
- **VS Code**
- *(Optional, for OCR on scanned images/IDs)*: **Tesseract OCR** — download from UB-Mannheim Windows installer (`https://github.com/UB-Mannheim/tesseract/wiki`).

### Step 1: Open Project in VS Code
Open the `Proofly` folder in VS Code (`File -> Open Folder...`).

### Step 2: Set Up the Backend (Terminal 1)
Open a PowerShell terminal in VS Code (`Ctrl + `` ` ``) and run:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

> **Tip:** If PowerShell blocks `Activate.ps1`, run once:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

Start the FastAPI backend:
```powershell
uvicorn app.main:app --reload --port 8000
```
Open `http://127.0.0.1:8000/docs` in your browser to see the live Swagger API docs!

### Step 3: Set Up the Frontend (Terminal 2)
Open a **second** terminal in VS Code (`+` icon) and run:

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open **`http://localhost:5173`** in your browser!

### Shortcut for Future Runs
Once dependencies are installed, you can start **both** servers anytime by:
- Running **`start-dev.bat`** (double-click) or **`.\start-dev.ps1`**, **OR**
- In VS Code: press `Ctrl+Shift+P` → **Tasks: Run Task** → **`PROOFLY: Start Full Stack`**.

---

## Configuring Optional API Keys (`backend/.env`)

PROOFLY runs completely out-of-the-box in **honest local forensic mode** with no API keys required. To unlock optional external features, edit `backend/.env`:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Strong random JWT signing key (change before deployment!) |
| `DATABASE_URL` | Defaults to SQLite (`sqlite:///./proofly.db`). Change to PostgreSQL URL anytime (`postgresql+psycopg2://user:pass@localhost:5432/proofly`). |
| `TESSERACT_CMD` | Windows path if Tesseract isn't in PATH, e.g., `C:\Program Files\Tesseract-OCR\tesseract.exe` |
| `HIVE_AI_API_KEY` | Optional cloud pretrained AI-image detector |
| `SIGHTENGINE_API_USER` / `SECRET` | Optional Sightengine AI detection credentials |
| `DIGILOCKER_CLIENT_ID` / `SECRET` | Optional authorised DigiLocker integration credentials |
| `UNIVERSITY_VERIFY_API_URL` / `KEY` | Optional university registrar verification endpoint |

**Never commit `backend/.env` or hardcode API keys.**

---

## Migrating SQLite → PostgreSQL

1. Install driver: `pip install psycopg2-binary`
2. Set `DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/proofly` in `backend/.env`.
3. Restart FastAPI — SQLAlchemy creates all tables automatically on startup.

---

## Troubleshooting

| Issue | Fix |
|---|---|
| `uvicorn: command not found` | Activate the venv first: `.\.venv\Scripts\Activate.ps1` inside `backend\`. |
| `OCR status: Tesseract OCR binary is not installed` | Install Tesseract for Windows and set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `backend/.env`, then restart FastAPI. |
| Frontend cannot reach backend (`Network Error`) | Confirm FastAPI is running on `http://127.0.0.1:8000` (check Terminal 1 and visit `/api/system/health`). |
| `CORS error` | Ensure `CORS_ORIGINS` in `backend/.env` includes `http://localhost:5173,http://127.0.0.1:5173`. |
| `bcrypt` install issue on Windows | Upgrade pip (`python -m pip install --upgrade pip`) and use Python 3.10–3.12. |
| Reset local database | Stop backend, delete `backend/proofly.db`, and restart backend. |

---

## Honest Limitations & Ethics Notice

- Automated forensic and AI-detection engines produce **probabilistic indicators**, not absolute legal proof.
- Compression from messaging apps (WhatsApp, Telegram) and scanners can legitimately remove metadata and introduce artifacts.
- PROOFLY **never** claims an identity document or marks card is officially verified unless an authorised issuer API confirms it.
