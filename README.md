# ResumeAI — Smart AI Resume Screener & Recruiter Analytics Engine

> An intelligent, production-grade recruitment automation platform that parses candidate resumes in 22ms, extracts structured career profiles, and evaluates candidate-job fit using a **Two-Stage Gemini LLM Pipeline** with multi-tier fallback resilience, calibrated scoring, and instant CSV reporting.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3.x%20%2F%202.5-4285F4?style=flat&logo=google&logoColor=white)](https://ai.google.dev)
[![PyMuPDF](https://img.shields.io/badge/PyMuPDF-22ms%20Parser-red?style=flat)](https://pymupdf.readthedocs.io)
[![SQLite](https://img.shields.io/badge/SQLite-SQLAlchemy-003B57?style=flat&logo=sqlite&logoColor=white)](https://sqlite.org)
[![Tests Passing](https://img.shields.io/badge/Tests-13%20Passed%20(0.11s)-success?style=flat)](#-7-quick-start)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> 💡 **Zero-Infrastructure Portability:** Runs self-contained locally with embedded SQLite; automatically engages an offline deterministic heuristic engine if cloud AI keys are unavailable.

A high-performance AI recruitment automation engine built with FastAPI, PyMuPDF, and Google Gemini. Solves keyword-stuffing exploits and semantic ATS blindness by combining sub-25ms document ingestion with a decoupled two-stage LLM reasoning pipeline, achieving a 74.5% token payload reduction and calibrated 1.0–10.0 fit scoring.

```text
⚡ 22.0 ms Ingestion  ·  🧠 74.5% Token Reduction  ·  🛡️ 100% Zero-Crash Availability  ·  📊 2.5–8.3 / 10 Score Spread
```

---

<!-- ════════════════════════════════════════════════════════════════════════════
     HERO ZONE — Recruiter completes here (First 1–2 scrolls, <75 lines)
     ════════════════════════════════════════════════════════════════════════════ -->

## 🌟 1. Key Features & Visual Walkthrough

<p align="center">
  <img src="screenshots/02-analysis-result.png" width="85%" alt="ResumeAI — Candidate Fit Evaluation & Insights" /><br/>
  <em>Deep candidate fit evaluation displaying calibrated score ring, detected skills, career chronology, and AI-identified qualification gaps</em>
</p>

<details>
<summary>📸 <strong>Click to view additional recruiter workflows (Batch Queue, Leaderboard & Workspace)</strong></summary>
<br>

<p align="center">
  <img src="screenshots/01-upload-interface.png" width="85%" alt="Batch Upload Interface & Real-Time Stats" />
  <br>
  <em>Batch upload dropzone with multi-file staging queue, file size badges, and auto-saved job description</em>
</p>

<p align="center">
  <img src="screenshots/03-candidate-leaderboard.png" width="85%" alt="Ranked Candidate Leaderboard & CSV Reporting" />
  <br>
  <em>Interactive candidate leaderboard with color-coded fit tier badges and one-click CSV export</em>
</p>

<p align="center">
  <img src="screenshots/04-recruiter-dashboard.png" width="85%" alt="Full Recruiter Workspace Overview" />
  <br>
  <em>Clean recruiter dashboard workspace layout with upload panel and candidate queue</em>
</p>

</details>

* 🧠 **Two-Stage Decoupled LLM Pipeline:** Decouples fast entity extraction (`gemini-3.1-flash-lite`, 1.92s) from deep contextual reasoning (`gemini-3.6-flash`, 11.77s), slashing prompt token payload by **74.5%**.
* ⚡ **Ultra-Fast PDF Parsing:** Ingests and extracts raw text streams from multi-page resumes in **22.0 ms** via C-accelerated PyMuPDF (`fitz`), bypassing Python GIL bottlenecks.
* 🛡️ **Multi-Tier Resilient Safety Net:** 3-tier cascade (SDK Schema $\to$ JSON Auto-Repair $\to$ Pure-Python Offline Heuristics) guaranteeing 100% screening completion during API rate limits or network drops.
* 📊 **Calibrated Recruiter Scoring:** Enforces strict anchor rubrics ($1.0\text{--}10.0$) preventing polite LLM clustering, with interactive slide-out profile drawers and streaming CSV exports.

---

## ⚡ 2. Benchmarked Performance

*Empirical metrics measured across sample evaluation datasets using `scripts/benchmark.py`:*

| Metric | Measured Value | Operational Guarantee / Significance |
| :--- | :--- | :--- |
| **Document Ingestion (PyMuPDF)** | **`22.0 ms`** / doc | Near-instant text extraction (15x–25x faster than pure-Python `pdfplumber`). |
| **Stage 1 Entity Extraction** | **`1.92 s`** / resume | Sub-2s extraction using `gemini-3.1-flash-lite` with 100% schema compliance. |
| **Stage 2 Contextual Scoring** | **`11.77 s`** / candidate | In-depth semantic evaluation, calibrated scoring, and gap detection via `gemini-3.6-flash`. |
| **End-to-End Pipeline Latency** | **`13.72 s`** / candidate | Full two-stage screening cycle (deterministic offline fallback executes in **`<50 ms`**). |
| **Token Payload Compression** | **`74.5% reduction`** | Shrinks ~4,000–6,000 char raw text to ~800–1,100 char structured JSON before Stage 2. |
| **Score Discrimination Spread** | **`2.5 to 8.3 / 10`** | Wide calibrated spread eliminating polite LLM grade inflation (7.5–8.5 bias). |
| **Automated Test Suite** | **`13 tests in 0.11s`** | 100% test pass rate across parser regexes and FastAPI endpoint contracts. |

---

<!-- ════════════════════════════════════════════════════════════════════════════
     DEEP-DIVE ZONE — Hiring managers & staff engineers continue here
     ════════════════════════════════════════════════════════════════════════════ -->

## 🏗️ 3. System Architecture & Request Lifecycle

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              RECRUITER WEB INTERFACE                                   │
│    HTML5  ·  Glassmorphic CSS3  ·  Vanilla ES6+ JS  ·  Jinja2 Server-Rendered SPA      │
│    [Batch Drag & Drop Queue]     [Auto-Saved JD Memory]     [SVG Score Progress Ring]   │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │ HTTP Multipart Upload (PDFs) / REST JSON
                                            ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              FASTAPI BACKEND SERVICE                                   │
│    Uvicorn ASGI  ·  Lifespan Startup Recovery  ·  Pydantic v2 Contract Validation      │
└─────────────────────┬──────────────────────────────────────────────┬───────────────────┘
                      │                                              │
                      ▼                                              ▼
┌──────────────────────────────────────────┐  ┌──────────────────────────────────────────┐
│ DOCUMENT INGESTION (PyMuPDF)             │  │ PERSISTENCE LAYER (SQLAlchemy + SQLite)  │
│ • C-accelerated MuPDF engine             │  │ • resumes.db with automated migrations   │
│ • 22.0ms / document text extraction      │  │ • Stores JSON skills, gaps, & narratives │
└─────────────────────┬────────────────────┘  └──────────────────────▲───────────────────┘
                      │ Raw Text (~4-6k chars)                       │ Save / Query
                      ▼                                              │
┌────────────────────────────────────────────────────────────────────┴───────────────────┐
│ AI REASONING & EVALUATION ENGINE (Google Gemini + Pydantic v2)                         │
│                                                                                        │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ STAGE 1: Structured Entity Extraction (gemini-3.1-flash-lite, 1.92s)           │   │
│   │ Distills raw resume into strict Pydantic ExtractedResume (Name, Exp, Skills)   │   │
│   └───────────────────────────────────────┬────────────────────────────────────────┘   │
│                                           │ 74.5% Token Payload Compression            │
│                                           ▼                                            │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ STAGE 2: Deep Contextual Candidate-Job Fit Evaluation (gemini-3.6-flash, 11.7s)│   │
│   │ Evaluates profile against JD: Calibrated Score (1-10), Strengths, Gaps, Logic  │   │
│   └───────────────────────────────────────┬────────────────────────────────────────┘   │
│                                           │ Graceful Fallback if API Offline           │
│                                           ▼                                            │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ TIER 3: Deterministic Offline Heuristic Engine (Python Standard Library, <50ms)│   │
│   │ Score = 0.50(Skills Overlap) + 0.35(Experience Ratio) + 0.15(Education Weight) │   │
│   └────────────────────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

1. **Ingress & Parsing:** The recruiter drops candidate PDFs; PyMuPDF extracts plain text streams in ~22ms per file.
2. **Stage 1 (Extraction):** `gemini-3.1-flash-lite` parses raw text into a strict `ExtractedResume` schema, computing chronological work dates against the active year in 1.92s.
3. **Stage 2 (Reasoning):** The compact profile (~74.5% fewer tokens) and job description are evaluated by `gemini-3.6-flash`, producing calibrated 1.0–10.0 scores, key strengths, and missing qualification gaps.
4. **Resilience Fallback:** If the API is unreachable, the offline deterministic engine scores candidates using regex token intersection and tenure ratios in <50ms.
5. **Persistence & Presentation:** Evaluations are stored in SQLite and displayed on the interactive leaderboard.

---

## 🏛️ 4. Key Architectural Decisions

| ADR | Decision Title | Status | Context & Problem Trigger | Chosen Solution & Trade-offs |
| :--- | :--- | :---: | :--- | :--- |
| **ADR-01** | **Decoupled Two-Stage LLM Pipeline** | **Accepted** | Monolithic prompt caused 20s+ latencies, severe token bloat, and hallucinated work experience. | Stage 1 extraction (`flash-lite`) $\to$ Stage 2 scoring (`flash`). Slashes input tokens by 74.5% and enforces clean separation between fact extraction and evaluation. |
| **ADR-02** | **Contextual LLM Reasoning vs. Vector RAG** | **Accepted** | Vector embeddings have zero temporal math capabilities (cannot distinguish 6 months from 6 years) and fail on negative constraints. | Holistic semantic LLM reasoning evaluating structured profiles against requirements. Captures genuine candidate seniority and qualification fit. |
| **ADR-03** | **Multi-Tier Resilient Fallback Cascade** | **Accepted** | Cloud LLM rate limits (429) or malformed JSON responses abort multi-candidate batch jobs. | 3-tier cascade: Pydantic Schema $\to$ JSON/Regex Auto-Repair $\to$ Pure-Python Offline Heuristic Engine. Guarantees 100% pipeline reliability during outages. |

---

## 🔬 5. Consistency & Failure Model

| Scenario / Failure Mode | System Behavior & Guarantee | Automatic Recovery Mechanism |
| :--- | :--- | :--- |
| **Cloud Gemini API Outage / 429** | Ingestion, text parsing, and database queries remain fully operational. | System cascades to secondary models; falls back to Tier 3 offline heuristics (<50ms). |
| **Corrupted / Blank PDF Upload** | Staging queue remains intact; remaining batch resumes evaluate successfully. | Partial batch fault isolation catches error, logs failure, and continues to next file. |
| **Server Process Killed Mid-Batch** | All candidates evaluated prior to termination are committed to SQLite. | FastAPI application lifespan hook (`repair_pending_resumes`) auto-heals records on next boot. |
| **SQLite File Lock / Concurrency** | Reads and queries execute safely across async threadpool executors. | Scoped session lifecycle (`try...finally: db.close()`) ensures instant lock reclamation. |

---

## 🚀 6. Tech Stack

| Layer / Concern | Technology | Version | Purpose & Architectural Rationale |
| :--- | :--- | :--- | :--- |
| **Backend REST API** | **FastAPI** | `0.104.1` | Asynchronous routing, request validation, and OpenAPI documentation |
| **ASGI Server** | **Uvicorn** | `0.24+` | Lightning-fast ASGI web server built on `uvloop` (C-based event loop) |
| **Document Ingestion** | **PyMuPDF (`fitz`)** | `1.23+` | C-extension PDF parser extracting text streams in 22.0ms |
| **AI LLM Engine** | **Google Gemini** | `SDK 1.0+` | Two-stage pipeline: `gemini-3.1-flash-lite` (Extraction) + `gemini-3.6-flash` (Scoring) |
| **Data Validation** | **Pydantic v2** | `2.5+` | High-speed Rust-based serialization and strict LLM JSON schema enforcement |
| **Primary Database** | **SQLite + SQLAlchemy** | `2.0+` | Zero-config embedded relational storage with automatic schema migrations |
| **Offline Heuristics**| **Python Standard Library** | `3.10+` | Deterministic token intersection and tenure formulas (`re`, `math`) |
| **Frontend Presentation**| **HTML5 & Vanilla CSS3** | Modern | Glassmorphic UI, CSS custom properties, and responsive grid layouts |
| **Frontend Client Logic**| **Vanilla JavaScript** | `ES6+` | Drag-and-drop batch queue, `localStorage` JD auto-save, and animated SVG rings |
| **Template Engine** | **Jinja2** | `3.1+` | Server-rendered single-page application delivered with zero Node.js build steps |

---

## ⚙️ 7. Quick Start

```bash
# 1. Clone & enter repository
git clone https://github.com/karnesh7/resume-screener.git
cd resume-screener

# 2. Set up virtual environment
python -m venv venv
# Windows (PowerShell): .\venv\Scripts\Activate.ps1
# macOS / Linux: source venv/bin/activate

# 3. Install dependencies & launch
pip install -r requirements.txt
python app.py
```
*Open **`http://localhost:8000`** in your browser. Interactive API docs are available at **`http://localhost:8000/docs`**.*

<details>
<summary>📋 <strong>Full installation runbook, environment variables, API reference & test commands</strong></summary>

### Prerequisites
* **Runtime:** Python 3.10+ (64-bit) | pip 23+
* **Database:** SQLite 3 (Zero-configuration embedded relational store in `resumes.db`)
* **AI Credentials:** [Google AI Studio API Key](https://aistudio.google.com/apikey) (*optional; platform automatically engages Tier 3 offline heuristics if omitted*)

### Environment Variables (`.env`)

| Variable | Description | Example / Default Value |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | Google Gemini API key for Stages 1 & 2 (*optional*) | `your_actual_gemini_api_key_here` |
| `EXTRACTION_MODEL` | Stage 1 factual entity extraction model override (*optional*) | `gemini-3.1-flash-lite` |
| `EVALUATION_MODEL` | Stage 2 contextual candidate evaluation model override (*optional*) | `gemini-3.6-flash` |
| `GEMINI_MODEL` | Backward-compatible alias for evaluation model (*optional*) | `gemini-3.6-flash` |

### Testing & Verification
```bash
# Run unit and API integration tests (13 tests in 0.11s)
python -m unittest discover tests -v

# Run quantitative latency and token compression benchmarks
python scripts/benchmark.py

# Discover live Gemini models and test real-time latency
python scripts/check_models.py
```

### API Reference

| Method | Endpoint | Auth | Description | Key Payload / Query Params |
| :--- | :--- | :---: | :--- | :--- |
| **`GET`** | `/health` | Public | Diagnostic health check & active model status | None |
| **`POST`**| `/upload-resume` | Public | Screen single resume (PDF file or raw text) | `file` (PDF) or `resume_text`, `job_description` (text or PDF/TXT file) |
| **`POST`**| `/batch-upload` | Public | Screen multiple PDF resumes simultaneously | `files` (`List[UploadFile]`), `job_description` (text or PDF/TXT file) |
| **`GET`** | `/shortlisted` | Public | Retrieve ranked candidates | `min_score` (optional float, default: `6.0`) |
| **`GET`** | `/resume/{resume_id}` | Public | Detailed candidate analysis & profile | `resume_id` (integer path parameter) |
| **`GET`** | `/export-csv` | Public | Download complete screening report as CSV | `min_score` (optional float filter) |
| **`POST`**| `/reanalyze-all`| Public | Batch re-evaluate stored candidates against new JD| `job_description` (string) |
| **`DELETE`**| `/reset` | Public | Clear all candidate database records | None |

</details>

---

## 💡 8. Engineering Takeaways

- **Decoupled Orchestration vs. Monolithic Simplicity:** Attempting to extract entities and perform deep evaluation in a single prompt seemed simpler, but resulted in 20s+ latencies and hallucinated career tenures. Decoupling extraction (`flash-lite`) from reasoning (`flash`) shrank the reasoning payload by **74.5%** while cutting inference cost and latency.
- **Defending Uptime with Deterministic Fallbacks:** External AI APIs will inevitably encounter rate limits (429) or transient outages. Building an offline mathematical rules engine into the core scoring pipeline ensured the application maintains **100% uptime** during batch screening sessions.
- **Score Calibration Over Natural LLM Agreeableness:** Standard LLM prompts suffer from conversational politeness, clustering nearly all candidates between 7.5 and 8.5/10. Enforcing rigid scoring anchors with boundary clamping achieved a realistic **2.5 to 8.3/10 dynamic score spread**, allowing recruiters to clearly differentiate junior mismatches from senior talent.

---

## 🗺️ 9. Roadmap

- **Background Batch Processing with Progress Bar:** Process 50+ resumes asynchronously in the background with a live progress indicator to support massive applicant pools.
- **Optical Character Recognition (OCR) Ingestion:** Integrate Tesseract/OCR preprocessing to extract text from scanned image resumes and non-digital PDFs.
- **Multi-Recruiter Collaboration (PostgreSQL):** Migrate from embedded SQLite to managed PostgreSQL with connection pooling to enable multi-tenant hiring team reviews.

---

## 📄 10. License

Distributed under the [MIT License](LICENSE).
