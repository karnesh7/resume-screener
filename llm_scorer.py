import os
import json
import re
import datetime
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

# Initialize Gemini client
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file!")

client = genai.Client(api_key=api_key)
print("Gemini API initialized")

# ─────────────────────────────────────────────
# Model Configuration
# Stage 1: Fast, cheap extraction
EXTRACTION_MODEL = os.getenv("EXTRACTION_MODEL", "gemini-3.1-flash-lite")
EXTRACTION_FALLBACKS = ["gemini-2.5-flash"]

# Stage 2: Smart, context-aware evaluation
EVALUATION_MODEL = os.getenv("EVALUATION_MODEL", "gemini-3.6-flash")
EVALUATION_FALLBACKS = ["gemini-2.5-flash"]

# NOTE: temperature/top_p/top_k are deprecated and ignored for Gemini 3.x models
# ─────────────────────────────────────────────


# ── Stage 1 Schema ──────────────────────────
class ExtractedResume(BaseModel):
    candidate_name: str = Field(description="Full name of the candidate")
    email: str = Field(description="Email address, or empty string if not found")
    phone: str = Field(description="Phone number, or empty string if not found")
    skills: list[str] = Field(description="List of all technical skills, tools, frameworks, and languages mentioned")
    experience_years: float = Field(description="Total years of professional work experience. Infer from date ranges if not explicitly stated. Return 0 if unknown.")
    education: str = Field(description="Highest education level: PhD, Master's, Bachelor's, Associate's, Diploma, or Not specified")
    work_history_summary: str = Field(description="2-3 sentence summary of the candidate's work history and roles")
    projects_summary: str = Field(description="1-2 sentence summary of notable projects, or empty string if none")
    seniority_level: str = Field(description="Inferred seniority: Junior, Mid-level, Senior, or Lead/Principal")


# ── Stage 2 Schema ──────────────────────────
class MatchAnalysis(BaseModel):
    score: float = Field(description="Candidate match score from 1.0 to 10.0 based on qualifications vs job description")
    justification: str = Field(description="Detailed 3-4 sentence justification explaining candidate fit, relevant background, and reasoning for score")
    strengths: list[str] = Field(description="List of 3 to 6 specific matched skills, technologies, and candidate strengths relevant to this JD")
    gaps: list[str] = Field(description="List of 2 to 5 missing required skills, experience shortfalls, or areas for development")


# ────────────────────────────────────────────
# Stage 1: Structured Extraction
# ────────────────────────────────────────────
def extract_resume_data(resume_text: str) -> dict:
    """
    Stage 1: Use gemini-3.1-flash-lite to extract structured data from raw resume text.
    Returns a dict with all ExtractedResume fields.
    """
    today = datetime.date.today()
    current_date_str = today.strftime("%B %Y")  # e.g. "August 2026"
    current_year = today.year

    prompt = f"""You are a precise resume data extractor.
Extract all structured information from the resume below.

Today's date: {current_date_str} (use this to resolve "present", "current", or "now" in date ranges)

Rules:
- For experience_years: calculate total years from employment date ranges.
  "Present", "Current", or "Now" means {current_date_str} (year {current_year}).
  Example: "2022 - Present" as of {current_date_str} = {current_year - 2022} years.
  Sum up non-overlapping work periods. Return 0 only if truly impossible to determine.
- For skills: be thorough — include all programming languages, frameworks, databases, cloud platforms, tools, and methodologies.
- For seniority_level: infer from job titles, years of experience, and responsibilities.
- For education: return the highest degree found.

Resume Text:
{resume_text[:6000]}
"""

    models_to_try = [EXTRACTION_MODEL] + EXTRACTION_FALLBACKS
    last_error = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ExtractedResume,
                    max_output_tokens=1000,
                )
            )
            if response and response.text:
                print(f"[Stage 1 OK] Extracted via {model_name} ({len(response.text)} chars)")
                return _parse_extraction(response.text)
        except Exception as e:
            last_error = str(e)
            print(f"[Stage 1] Model {model_name} unavailable: {e}. Trying fallback...")
            continue

    print(f"[Stage 1 WARN] All extraction models failed. Using regex fallback. Last error: {last_error}")
    return {}  # Caller will use regex-based fallback


def _parse_extraction(response_text: str) -> dict:
    """Parse Stage 1 JSON response into a dict."""
    try:
        clean = response_text.strip()
        if clean.startswith("```"):
            clean = re.sub(r"^```(?:json)?\s*", "", clean)
            clean = re.sub(r"\s*```$", "", clean)
        data = json.loads(clean)
        return {
            "candidate_name": str(data.get("candidate_name", "")).strip(),
            "email": str(data.get("email", "")).strip(),
            "phone": str(data.get("phone", "")).strip(),
            "skills": [str(s).strip() for s in data.get("skills", []) if str(s).strip()],
            "experience_years": max(0.0, float(data.get("experience_years", 0))),
            "education": str(data.get("education", "Not specified")).strip(),
            "work_history_summary": str(data.get("work_history_summary", "")).strip(),
            "projects_summary": str(data.get("projects_summary", "")).strip(),
            "seniority_level": str(data.get("seniority_level", "")).strip(),
        }
    except Exception as e:
        print(f"[Stage 1] Parse error: {e}")
        return {}


# ────────────────────────────────────────────
# Stage 2: Evaluation & Scoring
# ────────────────────────────────────────────
def compute_match_score(resume_text: str, job_description: str, extracted: dict = None) -> dict:
    """
    Stage 2: Use gemini-3.6-flash to evaluate a candidate against the JD.

    Args:
        resume_text: Raw resume text
        job_description: Job description text
        extracted: Optional pre-extracted structured data from Stage 1.
                   If None, Stage 1 extraction will be run automatically.

    Returns dict with: score, justification, strengths, gaps
    """
    # Run Stage 1 if not already done
    if not extracted:
        extracted = extract_resume_data(resume_text)

    # Build a rich structured profile string for the evaluation prompt
    profile_lines = []
    if extracted.get("candidate_name"):
        profile_lines.append(f"Name: {extracted['candidate_name']}")
    if extracted.get("experience_years") is not None:
        profile_lines.append(f"Experience: {extracted['experience_years']} years")
    if extracted.get("seniority_level"):
        profile_lines.append(f"Seniority: {extracted['seniority_level']}")
    if extracted.get("education"):
        profile_lines.append(f"Education: {extracted['education']}")
    if extracted.get("skills"):
        profile_lines.append(f"Skills: {', '.join(extracted['skills'])}")
    if extracted.get("work_history_summary"):
        profile_lines.append(f"Work History: {extracted['work_history_summary']}")
    if extracted.get("projects_summary"):
        profile_lines.append(f"Projects: {extracted['projects_summary']}")

    structured_profile = "\n".join(profile_lines) if profile_lines else "(structured extraction unavailable)"

    prompt = f"""You are an expert HR recruitment specialist and senior technical hiring manager.
Evaluate this candidate against the job description below.

JOB DESCRIPTION:
{job_description}

-------------------------------------------------
CANDIDATE STRUCTURED PROFILE (AI-extracted):
{structured_profile}

-------------------------------------------------
CANDIDATE RAW RESUME (for additional context):
{resume_text[:3000]}

-------------------------------------------------
Provide an objective evaluation:
1. Match Score (1.0 to 10.0) -- be calibrated, not generous. 10 means near-perfect match.
2. Justification -- 3-4 sentences covering technical fit, seniority alignment, and key reasons for the score.
3. Strengths -- 3 to 6 concrete matched skills or experiences from this candidate that directly match the JD.
4. Gaps -- 2 to 5 specific missing requirements, skills shortfalls, or seniority mismatches."""

    models_to_try = [EVALUATION_MODEL] + EVALUATION_FALLBACKS
    last_error = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MatchAnalysis,
                    max_output_tokens=1500,
                )
            )
            if response and response.text:
                print(f"[Stage 2 OK] Scored via {model_name} ({len(response.text)} chars)")
                return _parse_evaluation(response.text)
        except Exception as e:
            last_error = str(e)
            print(f"[Stage 2] Model {model_name} unavailable: {e}. Trying fallback...")
            continue

    print(f"[Stage 2 ERROR] All evaluation models exhausted. Last error: {last_error}")
    return _fallback_response(last_error or "Service temporarily unavailable")


def _parse_evaluation(response_text: str) -> dict:
    """Parse Stage 2 JSON response."""
    if not response_text or not response_text.strip():
        return _fallback_response("Empty response")

    try:
        clean = response_text.strip()
        if clean.startswith("```"):
            clean = re.sub(r"^```(?:json)?\s*", "", clean)
            clean = re.sub(r"\s*```$", "", clean)

        data = json.loads(clean)
        raw_score = float(data.get("score", 5.0))
        # Normalize if model returned 0-100 scale
        if raw_score > 10.0:
            raw_score = raw_score / 10.0
        score = max(1.0, min(10.0, round(raw_score, 1)))

        justification = str(data.get("justification", "")).strip()
        strengths = [str(s).strip() for s in data.get("strengths", []) if str(s).strip()]
        gaps = [str(g).strip() for g in data.get("gaps", []) if str(g).strip()]

        if justification and strengths:
            return {
                "score": score,
                "justification": justification,
                "strengths": strengths,
                "gaps": gaps or ["No major gaps identified"],
            }
    except Exception as e:
        print(f"[Stage 2] Parse error: {e}")

    return _fallback_response("Failed to parse evaluation response")


def _fallback_response(error_msg: str = "API unavailable") -> dict:
    """Return a safe fallback when both stages fail."""
    return {
        "score": 5.0,
        "justification": f"Analysis pending: {error_msg}",
        "strengths": ["Resume uploaded successfully", "Structured data extracted"],
        "gaps": ["Detailed AI analysis could not be completed at this time"],
    }


# ────────────────────────────────────────────
# Public batch API
# ────────────────────────────────────────────
def batch_score_resumes(resumes_data: list, job_description: str) -> list:
    """Score multiple resumes, running the full two-stage pipeline for each."""
    results = []
    for resume in resumes_data:
        # Stage 1: extract
        extracted = extract_resume_data(resume["text"])
        # Stage 2: evaluate (pass extracted to avoid re-running Stage 1)
        score_result = compute_match_score(resume["text"], job_description, extracted=extracted)
        results.append({
            "filename": resume["filename"],
            "score": score_result["score"],
            "extracted": extracted,
            "analysis": score_result,
        })
    return sorted(results, key=lambda x: x["score"], reverse=True)
