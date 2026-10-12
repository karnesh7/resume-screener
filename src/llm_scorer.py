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
# Stage 1: Fast, reliable structured extraction
EXTRACTION_MODEL = os.getenv("EXTRACTION_MODEL", "gemini-3.1-flash-lite")
EXTRACTION_FALLBACKS = [
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite-preview",
    "gemini-2.5-flash",
]

# Stage 2: Smart, context-aware candidate evaluation & reasoning (Best-in-class)
EVALUATION_MODEL = os.getenv("EVALUATION_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.6-flash"))
EVALUATION_FALLBACKS = [
    "gemini-3.6-flash",
    "gemini-2.5-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]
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


def _extract_text_from_response(response) -> str:
    """Extract text from Gemini response parts directly to suppress thought_signature SDK warnings."""
    if not response:
        return ""
    try:
        if hasattr(response, "candidates") and response.candidates:
            candidate = response.candidates[0]
            if hasattr(candidate, "content") and candidate.content and hasattr(candidate.content, "parts"):
                parts_text = [p.text for p in candidate.content.parts if hasattr(p, "text") and p.text]
                if parts_text:
                    return "".join(parts_text)
    except Exception:
        pass
    try:
        return response.text or ""
    except Exception:
        return ""


# ────────────────────────────────────────────
# Stage 1: Structured Extraction
# ────────────────────────────────────────────
def extract_resume_data(resume_text: str) -> dict:
    """
    Stage 1: Extract structured data from raw resume text.
    Returns a dict with all ExtractedResume fields.
    """
    today = datetime.date.today()
    current_date_str = today.strftime("%B %Y")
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
- For seniority_level: infer from job titles, years of experience, and responsibilities (Junior, Mid-level, Senior, Lead/Principal).
- For education: return the highest degree found (PhD, Master's, Bachelor's, Associate's, Diploma, Not specified).

Resume Text:
{resume_text[:6000]}
"""

    models_to_try = [EXTRACTION_MODEL] + [m for m in EXTRACTION_FALLBACKS if m != EXTRACTION_MODEL]
    last_error = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ExtractedResume,
                    max_output_tokens=3000,
                )
            )
            # Try SDK parsed object first
            if hasattr(response, "parsed") and response.parsed is not None:
                parsed_dict = _model_to_dict(response.parsed)
                if parsed_dict and (parsed_dict.get("candidate_name") or parsed_dict.get("skills")):
                    print(f"[Stage 1 OK] Extracted via {model_name} (SDK parsed)")
                    return parsed_dict

            resp_text = _extract_text_from_response(response)
            if resp_text:
                res = _parse_extraction(resp_text)
                if res and (res.get("candidate_name") or res.get("skills")):
                    print(f"[Stage 1 OK] Extracted via {model_name} ({len(resp_text)} chars)")
                    return res
        except Exception as e:
            last_error = str(e)
            print(f"[Stage 1] Model {model_name} unavailable: {e}. Trying fallback...")
            continue

    print(f"[Stage 1 WARN] All extraction models failed. Using regex fallback. Last error: {last_error}")
    return {}


def _model_to_dict(model_obj) -> dict:
    """Safely convert Pydantic or custom model object to dict."""
    try:
        if hasattr(model_obj, "model_dump"):
            data = model_obj.model_dump()
        elif hasattr(model_obj, "dict"):
            data = model_obj.dict()
        elif isinstance(model_obj, dict):
            data = model_obj
        else:
            data = {k: getattr(model_obj, k) for k in dir(model_obj) if not k.startswith("_")}

        return {
            "candidate_name": str(data.get("candidate_name", "")).strip(),
            "email": str(data.get("email", "")).strip(),
            "phone": str(data.get("phone", "")).strip(),
            "skills": [str(s).strip() for s in data.get("skills", []) if str(s).strip()],
            "experience_years": max(0.0, float(data.get("experience_years", 0) or 0)),
            "education": str(data.get("education", "Not specified")).strip(),
            "work_history_summary": str(data.get("work_history_summary", "")).strip(),
            "projects_summary": str(data.get("projects_summary", "")).strip(),
            "seniority_level": str(data.get("seniority_level", "")).strip(),
        }
    except Exception as e:
        print(f"[Stage 1] Model conversion error: {e}")
        return {}


def _parse_extraction(response_text: str) -> dict:
    """Parse Stage 1 JSON response with robust cleanup and repair."""
    if not response_text or not response_text.strip():
        return {}

    try:
        clean = _clean_json_string(response_text)
        data = json.loads(clean)
        return {
            "candidate_name": str(data.get("candidate_name", "")).strip(),
            "email": str(data.get("email", "")).strip(),
            "phone": str(data.get("phone", "")).strip(),
            "skills": [str(s).strip() for s in data.get("skills", []) if str(s).strip()],
            "experience_years": max(0.0, float(data.get("experience_years", 0) or 0)),
            "education": str(data.get("education", "Not specified")).strip(),
            "work_history_summary": str(data.get("work_history_summary", "")).strip(),
            "projects_summary": str(data.get("projects_summary", "")).strip(),
            "seniority_level": str(data.get("seniority_level", "")).strip(),
        }
    except Exception as e:
        print(f"[Stage 1] Parse error ({e}), attempting regex extraction...")
        return _regex_extract_stage1(response_text)


def _regex_extract_stage1(text: str) -> dict:
    """Extract Stage 1 fields using regex when JSON parsing fails."""
    data = {}
    name_m = re.search(r'"candidate_name"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', text)
    if name_m:
        data["candidate_name"] = name_m.group(1).strip()

    email_m = re.search(r'"email"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', text)
    if email_m:
        data["email"] = email_m.group(1).strip()

    phone_m = re.search(r'"phone"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', text)
    if phone_m:
        data["phone"] = phone_m.group(1).strip()

    exp_m = re.search(r'"experience_years"\s*:\s*([0-9]+(?:\.[0-9]+)?)', text)
    if exp_m:
        try:
            data["experience_years"] = float(exp_m.group(1))
        except ValueError:
            data["experience_years"] = 0.0

    edu_m = re.search(r'"education"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', text)
    if edu_m:
        data["education"] = edu_m.group(1).strip()

    sen_m = re.search(r'"seniority_level"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', text)
    if sen_m:
        data["seniority_level"] = sen_m.group(1).strip()

    skills_m = re.search(r'"skills"\s*:\s*\[(.*?)\]', text, re.DOTALL)
    if skills_m:
        skills = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', skills_m.group(1))
        data["skills"] = [s.strip() for s in skills if s.strip()]

    return data


# ────────────────────────────────────────────
# Stage 2: Evaluation & Scoring
# ────────────────────────────────────────────
def compute_match_score(resume_text: str, job_description: str, extracted: dict = None) -> dict:
    """
    Stage 2: Evaluate a candidate against the JD using Gemini or smart heuristic fallback.

    Args:
        resume_text: Raw resume text
        job_description: Job description text
        extracted: Optional pre-extracted structured data from Stage 1.

    Returns dict with: score, justification, strengths, gaps
    """
    # Ensure structured data is available
    if not extracted:
        extracted = extract_resume_data(resume_text)

    # Build structured profile string for evaluation prompt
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
Provide an objective, calibrated evaluation:
1. Match Score (1.0 to 10.0) -- 10 means near-perfect fit, 8-9 means strong fit, 6-7 means moderate fit, <5 means poor fit.
2. Justification -- 3-4 professional sentences covering technical fit, seniority alignment, and specific reasons for the score.
3. Strengths -- 3 to 6 concrete matched skills, technologies, and relevant experiences from this candidate that directly match the JD.
4. Gaps -- 2 to 5 specific missing requirements, technology shortfalls, or seniority mismatches."""

    models_to_try = [EVALUATION_MODEL] + [m for m in EVALUATION_FALLBACKS if m != EVALUATION_MODEL]
    last_error = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MatchAnalysis,
                    max_output_tokens=3000,
                )
            )
            # Try SDK parsed object first
            if hasattr(response, "parsed") and response.parsed is not None:
                parsed_res = _evaluation_model_to_dict(response.parsed)
                if parsed_res and parsed_res.get("justification"):
                    print(f"[Stage 2 OK] Scored via {model_name} (SDK parsed, score: {parsed_res['score']})")
                    return parsed_res

            resp_text = _extract_text_from_response(response)
            if resp_text:
                parsed_res = _parse_evaluation(resp_text, extracted, job_description)
                if parsed_res and parsed_res.get("justification") and not parsed_res["justification"].startswith("Analysis pending:"):
                    print(f"[Stage 2 OK] Scored via {model_name} ({len(resp_text)} chars, score: {parsed_res['score']})")
                    return parsed_res
        except Exception as e:
            last_error = str(e)
            print(f"[Stage 2] Model {model_name} unavailable: {e}. Trying fallback...")
            continue

    print(f"[Stage 2 WARN] All evaluation models exhausted. Generating smart heuristic analysis. Last error: {last_error}")
    return compute_heuristic_match(extracted, job_description, resume_text)


def _evaluation_model_to_dict(model_obj) -> dict:
    """Convert MatchAnalysis Pydantic object to validated dict."""
    try:
        if hasattr(model_obj, "model_dump"):
            data = model_obj.model_dump()
        elif hasattr(model_obj, "dict"):
            data = model_obj.dict()
        elif isinstance(model_obj, dict):
            data = model_obj
        else:
            data = {k: getattr(model_obj, k) for k in dir(model_obj) if not k.startswith("_")}

        raw_score = float(data.get("score", 5.0) or 5.0)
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
        print(f"[Stage 2] Object parsing error: {e}")

    return {}


def _clean_json_string(text: str) -> str:
    """Clean markdown backticks, trailing commas, and unescaped characters."""
    clean = text.strip()
    if clean.startswith("```"):
        clean = re.sub(r"^```(?:json)?\s*", "", clean)
        clean = re.sub(r"\s*```$", "", clean)

    # Remove trailing commas before closing braces/brackets
    clean = re.sub(r",\s*([\]}])", r"\1", clean)
    return clean.strip()


def _parse_evaluation(response_text: str, extracted: dict = None, job_description: str = "") -> dict:
    """Parse Stage 2 JSON response with multi-layer fallback & repair."""
    if not response_text or not response_text.strip():
        return compute_heuristic_match(extracted, job_description)

    # 1. Direct JSON parse
    try:
        clean = _clean_json_string(response_text)
        data = json.loads(clean)
        return _format_evaluation_data(data)
    except Exception as e:
        print(f"[Stage 2] JSON parse failed: {e}. Attempting JSON repair & regex...")

    # 2. Regex-based extraction of fields
    regex_res = _regex_extract_stage2(response_text)
    if regex_res and regex_res.get("justification") and regex_res.get("strengths"):
        return regex_res

    # 3. Fallback to smart heuristic matching
    return compute_heuristic_match(extracted, job_description)


def _format_evaluation_data(data: dict) -> dict:
    """Normalize and validate evaluation data dictionary."""
    raw_score = float(data.get("score", 5.0) or 5.0)
    if raw_score > 10.0:
        raw_score = raw_score / 10.0
    score = max(1.0, min(10.0, round(raw_score, 1)))

    justification = str(data.get("justification", "")).strip()
    strengths = [str(s).strip() for s in data.get("strengths", []) if str(s).strip()]
    gaps = [str(g).strip() for g in data.get("gaps", []) if str(g).strip()]

    if not justification:
        justification = "Candidate evaluated against technical requirements and experience qualifications."
    if not strengths:
        strengths = ["Technical skills aligned with job requirements"]
    if not gaps:
        gaps = ["No major blockers identified"]

    return {
        "score": score,
        "justification": justification,
        "strengths": strengths,
        "gaps": gaps,
    }


def _regex_extract_stage2(text: str) -> dict:
    """Extract Stage 2 fields using regex if JSON string is malformed or truncated."""
    try:
        score = 5.0
        score_m = re.search(r'"score"\s*:\s*([0-9]+(?:\.[0-9]+)?)', text)
        if score_m:
            raw = float(score_m.group(1))
            score = max(1.0, min(10.0, round(raw / 10.0 if raw > 10 else raw, 1)))

        just_m = re.search(r'"justification"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', text)
        justification = just_m.group(1).strip() if just_m else ""

        strengths = []
        str_m = re.search(r'"strengths"\s*:\s*\[(.*?)\]', text, re.DOTALL)
        if str_m:
            items = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', str_m.group(1))
            strengths = [s.strip() for s in items if s.strip()]

        gaps = []
        gaps_m = re.search(r'"gaps"\s*:\s*\[(.*?)\]', text, re.DOTALL)
        if gaps_m:
            items = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', gaps_m.group(1))
            gaps = [g.strip() for g in items if g.strip()]

        if justification and strengths:
            return {
                "score": score,
                "justification": justification,
                "strengths": strengths,
                "gaps": gaps or ["No major gaps identified"],
            }
    except Exception as e:
        print(f"[Stage 2] Regex extraction error: {e}")

    return {}


# ────────────────────────────────────────────
# Smart Local Heuristic Match Engine
# ────────────────────────────────────────────
def compute_heuristic_match(extracted: dict = None, job_description: str = "", raw_text: str = "") -> dict:
    """
    Intelligent offline / fallback matching engine.
    Calculates skill overlap, experience alignment, education fit, and produces
    detailed candidate strengths, gaps, and an objective justification.
    """
    extracted = extracted or {}
    candidate_name = extracted.get("candidate_name") or "The candidate"
    cand_skills = [s.strip() for s in extracted.get("skills", []) if s.strip()]
    cand_exp = float(extracted.get("experience_years", 0) or 0)
    cand_edu = extracted.get("education", "Not specified")
    cand_sen = extracted.get("seniority_level", "")
    history_summary = extracted.get("work_history_summary", "")

    # 1. Extract required experience from JD
    req_exp = 3.0  # default assumption
    exp_matches = re.findall(r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)', job_description, re.IGNORECASE)
    if exp_matches:
        try:
            req_exp = float(exp_matches[0])
        except ValueError:
            req_exp = 3.0

    # 2. Extract key JD skills by checking common tech terms in JD
    common_tech = [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Ruby", "PHP",
        "React", "Angular", "Vue", "Node.js", "Express", "Django", "Flask", "FastAPI", "Spring",
        "PostgreSQL", "Postgres", "MySQL", "MongoDB", "Redis", "SQLite", "DynamoDB", "SQL",
        "AWS", "Azure", "GCP", "Google Cloud", "Docker", "Kubernetes", "Git", "CI/CD", "Linux",
        "REST API", "RESTful", "GraphQL", "Microservices", "Kafka", "RabbitMQ", "Celery",
        "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "Pandas", "NumPy", "Scikit-Learn",
        "Agile", "Scrum", "Unit testing", "pytest", "JUnit"
    ]

    jd_lower = job_description.lower()
    jd_skills = []
    for tech in common_tech:
        pattern = r'\b' + re.escape(tech.lower()) + r'\b'
        if re.search(pattern, jd_lower):
            jd_skills.append(tech)

    # 3. Find matched skills and missing skills
    matched_skills = []
    cand_skills_lower = {s.lower(): s for s in cand_skills}

    # Normalize aliases (e.g. Postgres -> PostgreSQL, RESTful -> REST API)
    aliases = {
        "postgres": "postgresql",
        "postgresql": "postgres",
        "restful": "rest api",
        "restful apis": "rest api",
        "gcp": "google cloud",
        "google cloud": "gcp",
        "js": "javascript",
        "ts": "typescript",
    }

    for js in jd_skills:
        js_low = js.lower()
        if js_low in cand_skills_lower:
            matched_skills.append(cand_skills_lower[js_low])
        elif aliases.get(js_low) and aliases[js_low] in cand_skills_lower:
            matched_skills.append(cand_skills_lower[aliases[js_low]])

    matched_skills = list(dict.fromkeys(matched_skills))  # deduplicate preserving order
    missing_skills = [s for s in jd_skills if s.lower() not in cand_skills_lower and aliases.get(s.lower(), "") not in cand_skills_lower]

    # 4. Calculate score components
    # Skill score (0 to 10): ratio of matched skills vs key requirements
    total_jd_skills = max(len(jd_skills), 1)
    skill_ratio = min(1.0, len(matched_skills) / max(total_jd_skills * 0.7, 1))
    skill_score = skill_ratio * 10.0

    # Experience score (0 to 10)
    if req_exp > 0:
        exp_ratio = cand_exp / req_exp
        if exp_ratio >= 1.0:
            exp_score = min(10.0, 8.5 + (exp_ratio - 1.0) * 1.5)
        else:
            exp_score = max(2.0, exp_ratio * 7.5)
    else:
        exp_score = 7.5

    # Education score
    edu_score = 8.0
    if "phd" in cand_edu.lower() or "master" in cand_edu.lower():
        edu_score = 9.5
    elif "bachelor" in cand_edu.lower():
        edu_score = 8.5
    elif cand_edu == "Not specified":
        edu_score = 6.5

    # Composite weighted score
    final_score = (skill_score * 0.50) + (exp_score * 0.35) + (edu_score * 0.15)
    final_score = max(1.0, min(10.0, round(final_score, 1)))

    # 5. Build dynamic strengths
    strengths = []
    if matched_skills:
        display_matched = matched_skills[:5]
        strengths.append(f"Demonstrates proficiency in {len(matched_skills)} relevant skills: {', '.join(display_matched)}")

    if cand_exp >= req_exp and cand_exp > 0:
        strengths.append(f"Exceeds experience requirements with {cand_exp:g} years of professional background (vs {req_exp:g}+ years required)")
    elif cand_exp > 0:
        strengths.append(f"Possesses {cand_exp:g} years of relevant technical experience")

    if cand_edu and cand_edu != "Not specified":
        strengths.append(f"Holds a {cand_edu} degree aligning with academic qualifications")

    if history_summary:
        strengths.append(f"Solid track record: {history_summary[:90]}...")
    elif cand_sen:
        strengths.append(f"Demonstrates {cand_sen}-level engineering competence and project execution")

    if not strengths:
        strengths = ["Technical background and foundational programming experience identified"]

    # 6. Build dynamic gaps
    gaps = []
    if missing_skills:
        display_missing = missing_skills[:4]
        gaps.append(f"Lacks explicit mentions of required technologies: {', '.join(display_missing)}")

    if cand_exp < req_exp:
        shortfall = round(req_exp - cand_exp, 1)
        gaps.append(f"Experience shortfall of approximately {shortfall:g} years compared to the desired {req_exp:g}+ years")

    if not any("cloud" in s.lower() or s.lower() in ("aws", "azure", "gcp", "docker", "kubernetes") for s in cand_skills):
        gaps.append("Limited demonstrated exposure to containerization or modern cloud deployment practices")

    if not gaps:
        gaps = ["Minor skill development opportunities in specialized domain tooling"]

    # 7. Build dynamic justification
    fit_label = "an exceptional" if final_score >= 8.5 else ("a strong" if final_score >= 7.0 else ("a moderate" if final_score >= 5.5 else "a developing"))
    skill_summary = f"matches {len(matched_skills)} core technical requirements ({', '.join(matched_skills[:3])})" if matched_skills else "shows foundational capabilities"
    exp_summary = f"with {cand_exp:g} years of experience vs {req_exp:g}+ years requested" if cand_exp > 0 else "with entry-level background"
    gap_summary = f"Areas for further evaluation include {', '.join(missing_skills[:2])}." if missing_skills else "Candidate meets the primary baseline qualifications."

    justification = (
        f"{candidate_name} is {fit_label} candidate for this role with a match score of {final_score}/10. "
        f"The candidate {skill_summary} {exp_summary}. "
        f"{gap_summary}"
    )

    return {
        "score": final_score,
        "justification": justification,
        "strengths": strengths[:5],
        "gaps": gaps[:4],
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

