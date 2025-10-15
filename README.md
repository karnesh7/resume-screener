# 🎯 Smart Resume Screener

An AI-powered resume screening system that intelligently parses resumes, extracts structured data, and matches candidates with job descriptions using Google's Gemini LLM.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-green.svg)
![Gemini](https://img.shields.io/badge/Google-Gemini%202.0-orange.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 🌟 Features

### Core Functionality
- **Intelligent Resume Parsing**: Extract structured data from PDF resumes including skills, experience, education, contact information
- **Dual Input Modes**: Accept both PDF files and plain text for resumes AND job descriptions
- **AI-Powered Matching**: Uses Google Gemini 2.0 Flash for semantic analysis and candidate-job fit scoring
- **Smart Scoring System**: 1-10 match score with detailed justification, strengths, and gaps analysis
- **Candidate Shortlisting**: Dynamic filtering based on customizable minimum score threshold
- **Real-time Stats Dashboard**: Track total resumes, average scores, shortlisted count, and top performers

### Technical Highlights
- RESTful API with FastAPI and automatic OpenAPI documentation
- SQLite database for persistent storage
- Advanced NLP-based skill extraction with 40+ technical keywords
- Responsive web UI with animations and modern design
- Structured LLM prompts optimized for consistent scoring
- Error handling and validation at every layer

## 🏗️ Architecture

```
┌─────────────────┐
│   Frontend UI   │  ← HTML/CSS/JS (Animated Dashboard)
└────────┬────────┘
         │
    ┌────▼────┐
    │ FastAPI │  ← REST API Layer
    └────┬────┘
         │
    ┌────▼─────────────────┐
    │   Core Processors    │
    ├──────────────────────┤
    │ -  PDF Parser (PyMuPDF)│
    │ -  Text Extractor     │
    │ -  Skill Matcher      │
    └────┬─────────────────┘
         │
    ┌────▼──────────┐
    │  Gemini API   │  ← AI Scoring Engine
    └────┬──────────┘
         │
    ┌────▼────────┐
    │   SQLite    │  ← Data Storage
    └─────────────┘
```

## 🚀 Tech Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | FastAPI (Python 3.8+) |
| **LLM** | Google Gemini 2.0 Flash Experimental |
| **PDF Parsing** | PyMuPDF (fitz) |
| **Database** | SQLite with SQLAlchemy ORM |
| **Frontend** | Vanilla JavaScript, HTML5, CSS3 |
| **API Docs** | Swagger UI (auto-generated) |

## 📋 Prerequisites

- Python 3.8 or higher
- Google Gemini API key ([Get one free](https://aistudio.google.com/apikey))
- pip (Python package manager)

## ⚙️ Installation & Setup

### 1. Clone the Repository
```
git clone https://github.com/karnesh7/resume-screener.git
cd resume-screener
```

### 2. Create Virtual Environment
```
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```
pip install -r requirements.txt
```

### 4. Set Up Environment Variables
Create a `.env` file in the project root:
```
GEMINI_API_KEY=your_gemini_api_key_here
```

### 5. Run the Application
```
python app.py
```

The application will start on `http://localhost:8000`

## 📖 Usage

### Web Interface
1. Open browser to `http://localhost:8000`
2. Choose input mode:
   - **Job Description**: Text input or PDF upload
   - **Resume**: PDF upload or text input
3. Click "Analyze Resume"
4. View detailed match analysis with score, strengths, and gaps
5. Check shortlisted candidates in the right panel
6. Adjust minimum score filter as needed

### API Endpoints

#### 1. Upload Resume for Analysis
```
POST /upload-resume
Content-Type: multipart/form-data

Parameters:
- file: PDF resume (optional if resume_text provided)
- resume_text: Plain text resume (optional if file provided)
- job_description: Job description text (optional if job_description_file provided)
- job_description_file: PDF/TXT job description (optional if job_description provided)
```

**Response:**
```
{
  "success": true,
  "resume_id": 1,
  "candidate_name": "John Doe",
  "filename": "john_resume.pdf",
  "structured_data": {
    "skills": ["Python", "FastAPI", "Docker", "AWS"],
    "experience_years": 5,
    "education": "Master's",
    "email": "john@example.com",
    "phone": "+1234567890"
  },
  "match_analysis": {
    "score": 8.5,
    "justification": "Strong Python and FastAPI experience aligns well with requirements...",
    "strengths": [
      "5+ years Python development",
      "FastAPI production experience",
      "Cloud deployment expertise"
    ],
    "gaps": [
      "No Kubernetes experience mentioned",
      "Limited ML background"
    ]
  }
}
```

#### 2. Get Shortlisted Candidates
```
GET /shortlisted?min_score=6.0
```

**Response:**
```
{
  "total_shortlisted": 3,
  "min_score": 6.0,
  "candidates": [
    {
      "id": 1,
      "candidate_name": "John Doe",
      "filename": "john_resume.pdf",
      "score": 8.5,
      "skills": ["Python", "FastAPI", "Docker"],
      "experience_years": 5,
      "education": "Master's",
      "justification": "Strong technical match..."
    }
  ]
}
```

#### 3. Get Resume Details
```
GET /resume/{resume_id}
```

#### 4. API Documentation
Access interactive Swagger UI at: `http://localhost:8000/docs`

## 🤖 LLM Integration

### Prompt Engineering Strategy

The system uses carefully crafted prompts for consistent, high-quality scoring:

```
prompt = f"""You are an expert HR recruiter analyzing candidate-job fit. 
Analyze the resume against the job description.

Job Description:
{job_description}

Resume:
{resume_text}

Provide your analysis in the following format:
Score: [number from 1-10, where 10 is perfect match]
Justification: [2-3 sentences explaining the score]
Strengths: 
- [strength 1]
- [strength 2]
- [strength 3]
Gaps:
- [gap 1]
- [gap 2]

Be specific and reference actual skills/experience from the resume."""
```

### LLM Configuration
- **Model**: `gemini-2.0-flash-exp`
- **Temperature**: 0.3 (for consistent scoring)
- **Max Tokens**: 600
- **Strategy**: Structured output parsing with fallback handling

### Why This Works
1. **Role Definition**: Establishes clear HR recruiter context
2. **Structured Format**: Ensures parseable, consistent responses
3. **Specific Instructions**: "Reference actual skills" prevents generic answers
4. **Low Temperature**: Reduces randomness in scoring
5. **Explicit Scoring Scale**: 1-10 with clear interpretation

## 📁 Project Structure

```
resume-screener/
├── app.py                   # FastAPI main application
├── resume_parser.py         # PDF extraction & data parsing
├── llm_scorer.py            # Gemini API integration & scoring
├── database.py              # SQLAlchemy models & setup
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (API keys)
├── .gitignore               # Git ignore rules
├── README.md                # This file
├── static/
│   ├── css/
│   │   └── style.css        # Responsive UI styles
│   └── js/
│       └── app.js           # Frontend logic & API calls
├── templates/
│   └── index.html           # Main web interface
├── uploads/                 # Uploaded resume storage
├── sample_data/             # Test resumes (for demo)
├── test_api.py              # test file for API
├── sample_job_description   
└── resumes.db               # SQLite database (auto-created)
```

## 🎨 Screenshots

### Main Dashboard
![Dashboard](screenshots/1_upload_interface.png)
*Modern UI with dual input modes and real-time stats*

### Analysis Result
![Analysis](screenshots/2_analysis_result.png)
*Detailed match analysis with score, skills, and justifications*

### Shortlisted Candidates
![Shortlist](screenshots/3_shortlisted_view.png)
*Dynamic candidate filtering with customizable threshold*

## 🧪 Testing

### Run API Tests
```
python test_api.py
```

### Test Individual Components
```
# Test PDF parsing
from resume_parser import extract_text_from_pdf
text = extract_text_from_pdf('sample_data/resume.pdf')

# Test LLM scoring
from llm_scorer import compute_match_score
result = compute_match_score(resume_text, job_description)
```

## 🚀 Future Enhancements

- [ ] Batch resume processing (upload multiple resumes at once)
- [ ] Export shortlisted candidates to CSV/Excel
- [ ] Advanced filtering (by skills, experience range, education)
- [ ] Authentication & user management


## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
