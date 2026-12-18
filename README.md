# AI Syllabus Analyzer

A bilingual (**English & Urdu RTL**) AI-powered university web application that extracts course syllabi from PDF (native or scanned via OCR) and DOCX documents, analyzes structure and topic prominence, generates summaries and practice questions, builds personalized study schedules, compares multiple syllabi, answers syllabus-grounded chat questions, and exports formatted PDF reports.

---

## Features

- **Document Ingestion & OCR:** Supports `.pdf` and `.docx` uploads in English, Urdu, and mixed scripts; detects empty, corrupted, oversized, unsupported, and password-protected files; automatically falls back to OCR (`Tesseract eng+urd` or OpenRouter Vision) on scanned or broken-font pages.
- **Structured Syllabus Analysis:** Extracts course title, code, description, objectives, learning outcomes, chapters/units, topics/subtopics, references, difficulty (`Beginner` / `Intermediate` / `Advanced`), prerequisites, and prominence rankings (without fabricating exam predictions).
- **Bilingual AI Summaries & Translation:** Generates overall and per-topic summaries plus beginner-friendly concept explanations in English or Urdu (`اردو`), with English ↔ Urdu translation.
- **AI Question Generator:** Generates deduplicated MCQs, short-answer, long-descriptive, and conceptual questions with answers and explanations in English or Urdu.
- **Personalized Study Planner:** Schedules remaining topics before an exam date based on daily available hours, prerequisite order, difficulty, and importance, with revision days and feasibility advisories.
- **AI Study Chatbot & Multi-Syllabus Comparison:** Grounded syllabus Q&A assistant and cross-course topic overlap comparison.
- **Dashboard & RTL PDF Export:** Light & Dark SaaS themes, interactive Recharts visualizations, full UI RTL/LTR toggle, and downloadable bilingual PDF reports (`Complete`, `Analysis`, `Summaries`, `Questions`, `Study Plan`).

---

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (SQLite local / PostgreSQL production)
- **Document & OCR:** `pypdf`, `pdfplumber`, `pypdfium2`, `python-docx`, `pytesseract` (`eng+urd`), `langdetect`
- **AI:** OpenRouter OpenAI-compatible API (`openrouter/free` with `nvidia/nemotron-3.5-super-vl:free` fallback)
- **PDF Reports:** Jinja2 HTML/CSS templates rendered via `WeasyPrint` (Linux/Docker) or headless Edge/Chromium (Windows)

---

## Local Setup

### 1. Configure Environment Variables
Copy `.env.example` to `.env` (or `backend/.env`) and set your OpenRouter API key:
```bash
cp .env.example .env
# Edit .env and set OPENROUTER_API_KEY=your_actual_key
```
*(You can also enter a temporary browser-side key inside the **Settings** page.)*

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://127.0.0.1:8000/docs`.

> **Optional Local OCR:** Install [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) with `eng` and `urd` language packs for offline scanned PDF OCR, or set `OPENROUTER_API_KEY` for automatic OpenRouter Vision OCR fallback.

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Automated Tests

```bash
cd backend
.venv\Scripts\python -m pytest -v
```
To include the live OpenRouter API smoke test, set `OPENROUTER_API_KEY` in your environment or `backend/.env` before running `pytest`.

---

## Vercel Deployment (Single Project)

The React frontend and FastAPI backend are deployed together in **one Vercel project** using Vercel Services.

1. Import this repository into Vercel.
2. Set the Vercel project's **Root Directory** to the repository root (`.`), not `frontend/`.
3. Keep the repository's root `vercel.json`; it routes `/api/*` to FastAPI and all other paths to the React frontend.
4. Add `OPENROUTER_API_KEY` under Vercel → Project Settings → Environment Variables. Do not add it as a `VITE_*` variable.
5. Deploy the project.

No external PostgreSQL database is required for the basic upload-and-analyze demo. On Vercel, the app uses temporary SQLite storage under `/tmp`; saved syllabi and history are not guaranteed to persist between serverless instances or restarts. Uploads are limited to 4 MB. Scanned PDF pages use OpenRouter Vision OCR because Tesseract is not installed in the serverless runtime.

---

## Security & Git Hygiene
Never commit `.env`, API keys, SQLite `.db` files, or private uploaded syllabi. All sensitive artifacts are excluded via `.gitignore`.
