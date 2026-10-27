# Smart Resume Screener & Recruiter Analytics Engine

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3.x%20%2F%202.5-4285F4?style=flat&logo=google&logoColor=white)](https://ai.google.dev)
[![PyMuPDF](https://img.shields.io/badge/PyMuPDF-22ms%20Parser-red?style=flat)](https://pymupdf.readthedocs.io)
[![SQLite](https://img.shields.io/badge/SQLite-SQLAlchemy-003B57?style=flat&logo=sqlite&logoColor=white)](https://sqlite.org)
[![Tests Passing](https://img.shields.io/badge/Tests-13%20Passed%20(0.11s)-success?style=flat)](#-10-automated-testing--verification)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> An intelligent, production-grade AI recruitment platform that parses candidate resumes, extracts structured profiles via PyMuPDF in 22ms, and evaluates candidate-job fit using a **Two-Stage Gemini LLM Pipeline** with multi-tier fallback resilience, ranked leaderboards, and instant CSV reporting.

---

## 🎯 1. Problem Statement & Core Value Proposition

### The Problem Space
Technical recruiters and hiring managers face overwhelming application volumes when opening competitive engineering roles. The standard screening process suffers from major operational bottlenecks:
* **Manual Review Fatigue:** Evaluating hundreds of multi-page PDF resumes by hand takes hours of tedious reading, leading to inconsistent evaluations.
* **Naive Keyword Matchers (Legacy ATS):** Traditional ATS filters search for exact string matches, rejecting qualified candidates simply because they phrased skills differently (e.g., "PostgreSQL" vs. "Relational SQL").
* **Uncalibrated AI Scoring:** Naive LLM prompts suffer from polite grade inflation (clustering candidates between 7.5 and 8.5/10), making it impossible to separate top candidates from moderate fits.

### Why Naive Approaches Fail
* **Monolithic LLM Prompts:** Passing raw 10,000-character resumes with job descriptions into a single prompt causes token bloat, drives latencies >20s, and triggers severe hallucinations on dates and missing skills.
* **Pure Vector Cosine Similarity (RAG):** Dense vector similarity matches keywords well, but completely fails at temporal reasoning—it cannot differentiate 6 months of experience from 6 years, or analyze graduation dates.
* **Unbounded File Buffering:** Loading batches of PDF files directly into application memory risks out-of-memory crashes under burst multi-file uploads.

---

## 🌟 2. Key Features & Visual Walkthrough

* 🧠 **Two-Stage LLM Pipeline:** Decouples fast entity extraction (`gemini-3.1-flash-lite`, ~1.9s) from deep contextual evaluation (`gemini-3.6-flash`), slashing token payloads by **74.5%**.
* ⚡ **Ultra-Fast PDF Parsing:** Uses C-accelerated PyMuPDF (`fitz`) to extract raw text streams in **22.0 ms** per document.
* 🛡️ **Multi-Tier Fallback Cascade:** Resilient 3-tier cascade (Pydantic Schema $\to$ JSON Auto-Repair $\to$ Pure-Python Deterministic Heuristics) guaranteeing 100% uptime during API outages.
* 📦 **Multi-File Batch Queue:** Drag-and-drop interface with live file sizing, individual item removal, and auto-saved Job Description memory in `localStorage`.
* 📊 **Calibrated Scoring Rubric:** Scores candidate-job fit on a 1.0–10.0 scale, categorizing candidates into visual tiers (Strong Fit $\ge 7.5$, Moderate Fit $5.0–7.4$, Low Fit $< 5.0$).
* 📑 **One-Click CSV Export:** Downloads full recruiter analytics reports including ranks, scores, experience, education, contacts, strengths, and identified qualification gaps.

### Key Interface Screens

| 1. Multi-File Batch Queue & Interface | 2. Candidate Fit Evaluation & Insights |
|:---:|:---:|
| ![Batch Upload Queue](screenshots/01-upload-interface.png) | ![Candidate Analysis](screenshots/02-analysis-result.png) |
| *Batch file queue, auto-saved job description, and real-time stats* | *Score progress ring, seniority badges, key strengths, and qualification gaps* |

<p align="center">
  <b>3. Ranked Candidate Leaderboard & CSV Reporting</b><br>
  <img src="screenshots/03-candidate-leaderboard.png" alt="Candidate Leaderboard" width="480" />
  <br><i>Interactive candidate cards with fit tier badges and one-click CSV export</i>
</p>

<details>
<summary><b>📸 Click to view full dashboard overview</b></summary>

<p align="center">
  <img src="screenshots/04-recruiter-dashboard.png" alt="Full Dashboard Overview" width="480" />
  <br><i>Complete single-page recruiter dashboard layout</i>
</p>

</details>

---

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
│ • 22.0ms / document text extraction      │  │ • Stores JSON skills, gaps, & justifications│
└─────────────────────┬────────────────────┘  └──────────────────────▲───────────────────┘
                      │ Raw Text                                     │ Save / Query
                      ▼                                              │
┌────────────────────────────────────────────────────────────────────┴───────────────────┐
│ AI REASONING & EVALUATION ENGINE (Google Gemini + Pydantic v2)                         │
│                                                                                        │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ STAGE 1: Structured Entity Extraction (gemini-3.1-flash-lite)                  │   │
│   │ Distills raw resume into strict Pydantic ExtractedResume (Name, Exp, Skills)   │   │
│   └───────────────────────────────────────┬────────────────────────────────────────┘   │
│                                           │ 74.5% Token Payload Compression            │
│                                           ▼                                            │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ STAGE 2: Deep Contextual Candidate-Job Fit Evaluation (gemini-3.6-flash)       │   │
│   │ Evaluates profile against JD: Calibrated Score (1-10), Strengths, Gaps, Logic  │   │
│   └───────────────────────────────────────┬────────────────────────────────────────┘   │
│                                           │ Graceful Fallback if API Offline           │
│                                           ▼                                            │
│   ┌────────────────────────────────────────────────────────────────────────────────┐   │
│   │ TIER 3: Deterministic Offline Heuristic Engine (Python Standard Library)       │   │
│   │ Score = 0.50(Skills Overlap) + 0.35(Experience Ratio) + 0.15(Education Weight) │   │
│   └────────────────────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

1. **Ingress & Parsing:** The recruiter drops PDF resumes; PyMuPDF extracts raw text in ~22ms per file.
2. **Stage 1 (Extraction):** `gemini-3.1-flash-lite` extracts structured candidate metadata into `ExtractedResume` in 1.92s.
3. **Stage 2 (Reasoning):** The compact profile (~74.5% fewer tokens) and job description are evaluated by `gemini-3.6-flash`, generating calibrated 1.0–10.0 scores, key strengths, and missing qualification gaps.
4. **Resilience Fallback:** If the API is unreachable, the deterministic offline engine scores candidates using regex token intersection and experience ratios in <50ms.
5. **Persistence & Presentation:** Evaluations are stored in SQLite and displayed on the interactive leaderboard.

---

## ⚡ 4. Key Highlights & Benchmarked Performance

*Empirical metrics measured across sample evaluation datasets:*

| Metric Category | Measured Result | Engineering Impact & Significance |
|---|---|---|
| **Document Ingestion** | **22.0 ms** / resume | Near-instant raw PDF text extraction via C-accelerated PyMuPDF (`fitz`). |
| **Token Optimization** | **74.5% reduction** | Two-stage decoupling slashes input token payload sent to Stage 2 reasoning. |
| **Stage 1 Extraction** | **1.92 s** / resume | Sub-2s extraction using `gemini-3.1-flash-lite` with 100% schema compliance. |
| **Stage 2 AI Scoring** | **11.77 s** / candidate | In-depth contextual evaluation and score calibration via `gemini-3.6-flash`. |
| **Extraction Yield** | **29.2 skills** / resume | High-recall technical entity, framework, and tool recognition. |
| **Pipeline Reliability**| **100.0%** (0 crashes) | Multi-tier fallback (Pydantic Schema $\to$ JSON Repair $\to$ Offline Heuristics). |
| **Score Discrimination**| **2.5 to 8.3 / 10** spread | Calibrated anchor scoring prevents polite LLM clustering between 7.5 and 8.5. |
| **Test Suite Health** | **13 tests in 0.11s** | 100% automated unit and API integration test pass rate. |

---

## 🚀 5. Tech Stack & Engineering Rationale

| Layer / Component | Technology | Version | Engineering Role & Rationale |
|---|---|---|---|
| **Backend Framework** | **FastAPI** | `0.104.1` | Native asynchronous routing, non-blocking file streaming, and auto OpenAPI docs. |
| **ASGI Server** | **Uvicorn** | `0.24+` | Lightning-fast ASGI web server built on `uvloop` (C-based event loop). |
| **Document Ingestion** | **PyMuPDF (`fitz`)** | `1.23+` | C-extension PDF parser extracting text streams in 22ms (15x–25x faster than pure-Python). |
| **AI LLM Engine** | **Google Gemini** | `SDK 1.0+` | Two-stage pipeline: `gemini-3.1-flash-lite` (Extraction) + `gemini-3.6-flash` (Scoring). |
| **Data Validation** | **Pydantic v2** | `2.5+` | High-speed Rust-based serialization and strict LLM JSON schema enforcement. |
| **Persistence Engine** | **SQLite + SQLAlchemy** | `2.0+` | Zero-config embedded relational storage with automatic column migrations. |
| **Multipart Parsing** | **python-multipart** | `0.0.6+` | Non-blocking chunked streaming for multi-file binary PDF uploads. |
| **Frontend Presentation**| **HTML5 & Vanilla CSS3**| — | Lightweight glassmorphic UI, CSS custom properties, and responsive flex/grid layouts. |
| **Frontend Client Logic**| **Vanilla JavaScript** | `ES6+` | Drag-and-drop batch queue, `localStorage` JD auto-save, and animated SVG rings. |
| **Template Engine** | **Jinja2** | `3.1+` | Server-side template rendering delivering the single-page UI with zero Node.js build step. |
| **Testing** | **unittest & TestClient**| — | In-memory integration and regex parser verification suites. |

---

## 🏛️ 6. Key Architectural Decisions (ADRs)

| ADR ID | Decision Title | Problem & Trigger | Chosen Solution & Trade-offs |
|:---:|---|---|---|
| **ADR-01** | **Decoupled Two-Stage LLM Pipeline** | Monolithic prompt caused 20s+ latencies, severe token bloat, and hallucinated skills. | Stage 1 extraction (`flash-lite`) $\to$ Stage 2 scoring (`flash`). Slashes input tokens by 74.5% and enforces clean separation of concerns. |
| **ADR-02** | **Contextual LLM Reasoning vs. Vector RAG** | Vector embeddings fail at temporal math (tenure calculations) and nuanced trade-off logic. | LLM contextual reasoning evaluating structured profiles against requirements. Captures genuine candidate seniority and qualification fit. |
| **ADR-03** | **Multi-Tier Resilient Fallback Cascade** | Cloud LLM rate limits and unexpected JSON parsing errors cause recruiter downtime. | 3-tier cascade: Pydantic Schema $\to$ JSON/Regex Auto-Repair $\to$ Pure-Python Offline Heuristic Engine. Guarantees 100% pipeline reliability. |
| **ADR-04** | **C-Accelerated PyMuPDF vs. pdfplumber** | Pure-Python PDF parsers take 400–700ms per file, creating batch upload bottlenecks. | PyMuPDF (`fitz`) C-extension parses text in 22.0ms per document (15x–25x speedup). |
| **ADR-05** | **Embedded SQLite with JSON Columns** | External database servers (Postgres/Mongo) introduce unnecessary local setup overhead. | Embedded SQLite (`resumes.db`) with SQLAlchemy and JSON skill/gap columns. Zero configuration with seamless future Postgres portability. |
| **ADR-06** | **Automatic Startup State Recovery** | Server crashes during batch processing leave candidate records orphaned in pending state. | FastAPI Lifespan handler (`repair_pending_resumes`) automatically detecting and re-evaluating interrupted records on startup. |
| **ADR-07** | **Calibrated Anchor Scoring Rubric** | LLMs naturally suffer from polite grade inflation, clustering candidates between 7.5 and 8.5. | Strict anchor scoring rubric (1.0–10.0) with explicit penalties for missing non-negotiable requirements, ensuring wide score discrimination (2.5 to 8.3). |
| **ADR-08** | **Streaming Multipart Batch Processing** | Unbounded multi-file uploads risk running out of memory. | Streaming multipart upload handling with temporary disk buffering and bounded sequential processing. |

---

## 📁 7. Repository & Codebase Structure

```text
resume-screener/
├── app.py                     # FastAPI application entrypoint, routes, & CSV export
├── requirements.txt           # Python dependencies
├── README.md                  # Project documentation & architecture overview
│
├── src/                       # Core application package
│   ├── database.py            # SQLAlchemy models, SQLite engine, & schema auto-migrations
│   ├── llm_scorer.py          # Two-stage Gemini evaluation pipeline & prompt schemas
│   └── resume_parser.py       # PyMuPDF text extraction & regex entity parsers
│
├── scripts/                   # Utility & evaluation scripts
│   ├── benchmark.py           # Empirical benchmarking suite (measures latency & yield)
│   └── check_models.py        # Live Gemini model discovery & fallback updater CLI
│
├── tests/                     # Automated unit and API integration tests
│   ├── test_api.py            # API endpoint integration tests
│   └── test_parser.py         # Parser & regex unit tests
│
├── static/                    # Frontend styling & client logic
│   ├── css/style.css          # Glassmorphic UI, animations, score badges, toasts
│   └── js/app.js              # Batch upload queue, JD persistence, live updates
│
├── templates/                 # Jinja2 HTML templates
│   └── index.html             # Single-page recruiter dashboard UI
│
├── sample_data/               # Sample PDF resumes & sample JD for instant demo
├── screenshots/               # Visual application screenshots
└── .env                       # API credentials (not committed)
```

---

## ⚙️ 8. Installation & Developer Runbook

### Prerequisites
* **Python:** `3.10+` (64-bit)
* **Google AI Studio API Key:** Free API key from [Google AI Studio](https://aistudio.google.com/apikey)

---

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/karnesh7/resume-screener.git
cd resume-screener

# Create virtual environment
python -m venv venv

# Windows (PowerShell):
venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

### 2. Configure Environment Variables
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here

# Optional model overrides:
# EXTRACTION_MODEL=gemini-3.1-flash-lite
# EVALUATION_MODEL=gemini-3.6-flash
```

---

### 3. Launch Application
```bash
python app.py
```
* **Web Dashboard:** Open `http://localhost:8000` in your browser.
* **Interactive API Documentation:** Available at `http://localhost:8000/docs`.

---

## 📡 9. API Reference

| Method | Endpoint | Description | Query / Form Params |
|:---:|---|---|---|
| `GET` | `/health` | Diagnostic health check & active model status | None |
| `POST` | `/upload-resume` | Screen single resume (PDF or raw text) | `file` (PDF) or `resume_text`, `job_description` |
| `POST` | `/batch-upload` | Screen multiple PDF resumes simultaneously | `files` (List[UploadFile]), `job_description` |
| `GET` | `/shortlisted` | Retrieve ranked candidates | `min_score` (optional, default: `6.0`) |
| `GET` | `/resume/{id}` | Detailed candidate analysis & profile | `resume_id` (integer) |
| `GET` | `/export-csv` | Download complete screening report as CSV | `min_score` (optional filter) |
| `DELETE`| `/reset` | Clear candidate database records | None |

---

## 🧪 10. Automated Testing & Verification

### Run Automated Unit & API Integration Tests
```bash
python -m unittest discover tests -v
```
*(Runs 13 tests in ~0.11s verifying PDF parsing, regex extractors, and FastAPI endpoints)*.

### Run Quantitative Benchmark Suite
```bash
python scripts/benchmark.py
```
Profiles parsing latency, token compression, and LLM score calibration across resumes in `sample_data/`.

### Inspect & Auto-Update Active Gemini Models
```bash
# Discover live Gemini models and test real-time latency
python scripts/check_models.py

# Update fallback lists in src/llm_scorer.py with healthy models
python scripts/check_models.py --apply
```

---

## 🗺️ 11. Roadmap & Engineering Directions

- [ ] **Background Batch Processing with Progress Bar:** Process 50+ resumes at once in the background with a live progress indicator so the browser doesn't freeze during large applicant uploads.
- [ ] **Scanned Image & Photo Resume Support (OCR):** Add OCR text extraction so resumes submitted as scanned images, photos, or non-digital PDFs can still be read and scored.
- [ ] **Multi-Recruiter Collaboration (PostgreSQL):** Migrate from local SQLite to PostgreSQL so multiple recruiters on a hiring team can share and review shortlisted candidate pools together.

---

## 📄 12. License

Distributed under the [MIT License](LICENSE).
