# 🎯 Smart Resume Screener & Recruiter Analytics Engine

An intelligent, production-grade AI resume screening system that parses resumes, extracts structured candidate profiles, and evaluates candidate-job fit using a **Two-Stage Gemini LLM Pipeline** with automated batch processing, ranked leaderboards, and CSV reporting.

[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-3.x%20%2F%202.5-4285F4?style=flat&logo=google&logoColor=white)](https://ai.google.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-SQLAlchemy-003B57?style=flat&logo=sqlite&logoColor=white)](https://sqlite.org)
[![Tests](https://img.shields.io/badge/Tests-13%20Passed-success?style=flat&logo=pytest&logoColor=white)](#-automated-testing)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## ⚡ Highlights & Benchmarked Performance

| Metric | Result | Engineering Impact |
|---|---|---|
| **Document Ingestion** | **29.1 ms** / resume | Near-instant raw PDF text parsing via PyMuPDF |
| **Token Optimization** | **75.0% reduction** | Decoupled 2-stage architecture slashes LLM prompt payload |
| **Extraction Yield** | **27.6 skills** / resume | High-recall technical entity & metadata recognition |
| **Pipeline Reliability** | **100.0%** (0 crashes) | Multi-tier fallback (Pydantic Schema → JSON Repair → Regex) |
| **Test Suite Execution** | **0.114s** | 13 automated unit & API integration tests |

---

## 🌟 Key Features

### 🧠 Two-Stage LLM Evaluation Pipeline
- **Stage 1 (Structured Extraction)**: Uses lightweight `gemini-3.1-flash-lite` to extract candidate name, years of experience, seniority level, education, technical skills, work history, and contact information.
- **Stage 2 (Semantic Fit Analysis)**: Passes the compact structured profile and JD to `gemini-3.6-flash` (with automated fallback to `gemini-2.5-flash`) to generate calibrated 1.0–10.0 scores, professional justifications, key strengths, and identified qualification gaps.

### 📦 Multi-File Batch Screening & Drag-and-Drop Queue
- Drop or browse multiple candidate PDF resumes simultaneously.
- Interactive file queue displaying file names, formatted file sizes, individual removal (`×`), "+ Add more", and "Clear all".
- Screens entire batches against a job description in a single operation and automatically ranks candidates on a live leaderboard.

### 📊 Recruiter Analytics & CSV Export
- Single-click **"Export CSV"** to download complete screening reports including candidate rank, match score, seniority, experience, education, email, phone, skills, strengths, gaps, and AI justifications.

### 🎨 Modern Glassmorphic Dashboard
- **Score Fit Tiers**: Color-coded visual badges (**Strong Fit** ≥ 7.5 green, **Moderate Fit** 5.0–7.4 amber, **Low Fit** < 5.0 red).
- **Animated Score Ring**: SVG circle animation synchronized with candidate fit score.
- **Session Memory**: Real-time auto-saving of the Job Description in `localStorage` with a clean "Clear" action.
- **Interactive Leaderboard**: Click any candidate card in the leaderboard to instantly inspect their full evaluation in the result card.
- **Toast Notifications**: Replaced browser alerts with modern 4-tier toast notifications (`success`, `error`, `warning`, `info`).

### 🩺 Operational Health & Observability
- `GET /health` diagnostic endpoint returning server status, active Gemini model configuration, database connection, and candidate counts.

---

## 🏗️ Architecture & Processing Flow

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Recruiter Web Interface                         │
│     (Single/Batch Drag-and-Drop, JD Session Memory, Live Leaderboard)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP Multipart
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                         FastAPI Backend Layer                          │
│     (/upload-resume, /batch-upload, /shortlisted, /export-csv, /health)│
└───────────────────┬────────────────────────────────┬───────────────────┘
                    │                                │
        [1. PDF Parsing]                 [4. SQLite Persistence]
                    ▼                                ▼
     ┌───────────────────────┐            ┌────────────────────┐
     │  PyMuPDF Text Engine  │            │ SQLAlchemy Models  │
     │  (~29ms per document) │            │ (Auto-migrations)  │
     └──────────────┬────────┘            └────────────────────┘
                    │ Raw Text
                    ▼
     ┌────────────────────────────────────────────────────────┐
     │ STAGE 1: Structured Entity Extraction                  │
     │ Model: gemini-3.1-flash-lite                           │
     │ Output: Pydantic ExtractedResume Schema                │
     │ (Name, Seniority, Exp, Education, Skills, Contacts)    │
     └──────────────────────┬─────────────────────────────────┘
                    │ 75% Payload Reduction
                    ▼
     ┌────────────────────────────────────────────────────────┐
     │ STAGE 2: Deep Candidate-Job Fit Evaluation             │
     │ Model: gemini-3.6-flash (fallback: gemini-2.5-flash)   │
     │ Output: MatchAnalysis (Score 1-10, Justification, Gaps)│
     └────────────────────────────────────────────────────────┘
```

---

## 🚀 Tech Stack

| Component | Technology | Description |
|---|---|---|
| **Backend** | FastAPI (Python 3.8+) | Asynchronous REST API with automatic OpenAPI documentation |
| **LLM Engine** | Google Gemini (SDK v1.0+) | `gemini-3.1-flash-lite` (Extraction) + `gemini-3.6-flash` (Scoring) |
| **PDF Ingestion** | PyMuPDF (`fitz`) | High-speed C-extension PDF text extraction |
| **Data Validation** | Pydantic v2 | Strict JSON schema definitions & type validation |
| **Database** | SQLite + SQLAlchemy ORM | Relational storage with non-destructive auto-migrations |
| **Frontend** | Vanilla HTML5 / CSS3 / ES6 | Glassmorphism, CSS variables, `localStorage` persistence |
| **Testing** | Standard `unittest` + TestClient | 13 unit & API integration tests |

---

## 📁 Project Structure

```
resume-screener/
├── app.py                     # FastAPI application entrypoint, routes, & CSV export
├── requirements.txt           # Python dependencies
├── README.md                  # Project documentation & architecture overview
│
├── src/                       # Core application package
│   ├── __init__.py            # Module exports & package initialization
│   ├── database.py            # SQLAlchemy Resume model & schema auto-migrations
│   ├── llm_scorer.py          # Two-stage Gemini evaluation pipeline & prompt schemas
│   └── resume_parser.py       # PDF text extraction & regex parsers
│
├── scripts/                   # Utility & evaluation scripts
│   ├── benchmark.py           # Empirical benchmarking & performance measurement
│   └── check_models.py        # Live Gemini model discovery & fallback updater
│
├── docs/                      # Benchmark logs & improvement documentation
│   ├── benchmark_report.md    # Detailed empirical benchmark results
│   ├── benchmark_results.json # Machine-readable performance metrics
│   └── portfolio_improvements.md # Feature roadmap & implementation records
│
├── tests/                     # Automated test suites
│   ├── __init__.py
│   ├── test_api.py            # API endpoint integration tests
│   └── test_parser.py         # Parser & regex unit tests
│
├── static/                    # Frontend styling & client logic
│   ├── css/style.css          # Glassmorphic UI, animations, score badges, toasts
│   └── js/app.js              # Batch upload queue, JD persistence, live updates
│
├── templates/                 # Jinja2 HTML templates
│   └── index.html             # Single-page dashboard UI
│
├── sample_data/               # Sample PDF resumes & sample JD for instant demo
└── screenshots/               # Visual application screenshots
```

---

## ⚙️ Installation & Setup

### 1. Clone Repository
```bash
git clone https://github.com/karnesh7/resume-screener.git
cd resume-screener
```

### 2. Set Up Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
> Get a free API key from [Google AI Studio](https://aistudio.google.com/apikey).

### 5. Launch the Application
```bash
python app.py
```
Open **`http://localhost:8000`** in your browser. Interactive API documentation is available at **`http://localhost:8000/docs`**.

---

## 📡 API Reference

| Method | Endpoint | Description | Query / Body Params |
|---|---|---|---|
| `GET` | `/health` | Diagnostic health check | Active models, DB status, server time |
| `POST` | `/upload-resume` | Screen single resume (PDF or text) | `file` or `resume_text`, `job_description` |
| `POST` | `/batch-upload` | Screen multiple resumes simultaneously | `files` (List[PDF]), `job_description` |
| `GET` | `/shortlisted` | Retrieve ranked candidates | `min_score` (default: `6.0`) |
| `GET` | `/resume/{id}` | Detailed candidate analysis | `resume_id` (integer) |
| `GET` | `/export-csv` | Download candidate report as CSV | `min_score` (optional filter) |
| `DELETE`| `/reset` | Reset and clear database records | None |

---

## 🧪 Automated Testing & Benchmarks

### Run Automated Unit & API Tests
```bash
python -m unittest discover -s tests -p "test_*.py" -v
```
**Output:**
```
test_export_csv_endpoint (test_api.TestFastAPIEndpoints) ... ok
test_frontend_home (test_api.TestFastAPIEndpoints) ... ok
test_health_endpoint (test_api.TestFastAPIEndpoints) ... ok
test_resume_not_found (test_api.TestFastAPIEndpoints) ... ok
test_shortlisted_endpoint (test_api.TestFastAPIEndpoints) ... ok
test_upload_validation_errors (test_api.TestFastAPIEndpoints) ... ok
test_extract_education (test_parser.TestResumeParser) ... ok
test_extract_email_and_phone (test_parser.TestResumeParser) ... ok
test_extract_experience_date_ranges (test_parser.TestResumeParser) ... ok
test_extract_experience_explicit (test_parser.TestResumeParser) ... ok
test_extract_name (test_parser.TestResumeParser) ... ok
test_extract_skills (test_parser.TestResumeParser) ... ok
test_extract_structured_data (test_parser.TestResumeParser) ... ok
----------------------------------------------------------------------
Ran 13 tests in 0.114s — OK
```

### Run Quantitative Benchmark Suite
```bash
python scripts/benchmark.py
```
Empirical metrics and score distribution reports will be generated in `docs/benchmark_report.md` and `docs/benchmark_results.json`.

### Inspect & Auto-Update Active Gemini Models
```bash
# Discover live Gemini models and test real-time latency
python scripts/check_models.py

# Update fallback lists in src/llm_scorer.py with healthy models
python scripts/check_models.py --apply
```

---

## 🎨 Screenshots

### 1. Multi-File Batch Ingestion & Dashboard
![Upload Interface](screenshots/1_upload_interface.png)
*Batch upload queue, auto-saved job description, and real-time stats*

### 2. Candidate Evaluation & Score Calibration
![Analysis Result](screenshots/2_analysis_result.png)
*Seniority badges, score progress ring, contact info, strengths, and gaps*

### 3. Ranked Leaderboard & CSV Reporting
![Shortlisted View](screenshots/3_shortlisted_view.png)
*Interactive candidate cards with fit tier badges and one-click CSV export*

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
