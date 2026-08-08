import os
import json
import re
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

# Fallback model list for high availability
PREFERRED_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
MODELS_TO_TRY = list(dict.fromkeys([
    PREFERRED_MODEL,
    "gemini-2.5-flash",
    "gemini-2.0-flash"
]))


class MatchAnalysis(BaseModel):
    score: float = Field(description="Candidate match score from 1.0 to 10.0 based on qualifications vs job description")
    justification: str = Field(description="Detailed 3-4 sentence justification explaining candidate fit, relevant background, and reasoning for score")
    strengths: list[str] = Field(description="List of 3 to 6 specific matched skills, technologies, and candidate strengths")
    gaps: list[str] = Field(description="List of 2 to 5 missing required skills, experience shortfalls, or areas for development")


def compute_match_score(resume_text, job_description):
    """Use Gemini with structured JSON output and automatic model fallback"""
    
    prompt = f"""You are an expert HR recruitment specialist and senior technical hiring manager.
Conduct an objective, detailed evaluation of this candidate's resume against the target job description.

Job Description:
{job_description}

Resume Content:
{resume_text[:4000]}

Provide:
1. Match Score (1.0 to 10.0 scale, where 10 is ideal match).
2. Justification (3-4 full sentences explaining technical fit, relevance of past experience, and reasoning).
3. Strengths (3 to 6 bullet points of concrete matched skills, technologies, and achievements).
4. Gaps (2 to 5 bullet points identifying missing required skills, seniority differences, or missing tools)."""

    last_error = None
    for model_name in MODELS_TO_TRY:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MatchAnalysis,
                    temperature=0.2,
                    max_output_tokens=1500,
                )
            )
            
            if response and response.text:
                print(f"[OK] Response received via {model_name} ({len(response.text)} chars)")
                return parse_llm_response(response.text)
                
        except Exception as e:
            last_error = str(e)
            print(f"[Notice] Model {model_name} unavailable ({e}). Trying next fallback model...")
            continue

    print(f"ERROR: All Gemini models exhausted. Last error: {last_error}")
    return fallback_response(last_error or "Service temporarily unavailable")


def fallback_response(error_msg="API unavailable"):
    """Return fallback response when API fails"""
    return {
        "score": 5.0,
        "justification": f"Analysis pending: {error_msg}",
        "strengths": ["Resume uploaded successfully", "Structured data extracted"],
        "gaps": ["Detailed AI analysis could not be completed at this time"]
    }


def parse_llm_response(response_text):
    """Parse Gemini response from JSON or structured text fallback"""
    if not response_text or not response_text.strip():
        return fallback_response("Empty response")
    
    # 1. Try parsing structured JSON
    try:
        clean_json = response_text.strip()
        if clean_json.startswith("```"):
            clean_json = re.sub(r"^```(?:json)?\s*", "", clean_json)
            clean_json = re.sub(r"\s*```$", "", clean_json)
            
        data = json.loads(clean_json)
        raw_score = float(data.get("score", 5.0))
        # Handle 1-100 scale normalization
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
                "gaps": gaps or ["No major gaps identified"]
            }
    except Exception:
        pass

    # 2. Text parsing fallback
    lines = response_text.strip().split('\n')
    result = {
        "score": 5.0,
        "justification": "",
        "strengths": [],
        "gaps": []
    }
    
    current_section = None
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
            
        clean_header = line_clean.replace('*', '').strip()
        
        if clean_header.lower().startswith("score:"):
            score_text = clean_header.split(":", 1)[1].strip()
            match = re.search(r"(\d+(?:\.\d+)?)", score_text)
            if match:
                try:
                    s_val = float(match.group(1))
                    if s_val > 10.0:
                        s_val = s_val / 10.0
                    result["score"] = max(1.0, min(10.0, round(s_val, 1)))
                except ValueError:
                    result["score"] = 5.0
            current_section = "score"
        elif clean_header.lower().startswith("justification:"):
            result["justification"] = clean_header.split(":", 1)[1].strip()
            current_section = "justification"
        elif clean_header.lower().startswith("strengths:"):
            current_section = "strengths"
        elif clean_header.lower().startswith("gaps:"):
            current_section = "gaps"
        elif line_clean.startswith(("-", "•")) or (line_clean.startswith("*") and not line_clean.endswith("*")):
            bullet_content = line_clean.lstrip("-•* ").strip()
            if bullet_content:
                if current_section == "strengths":
                    result["strengths"].append(bullet_content)
                elif current_section == "gaps":
                    result["gaps"].append(bullet_content)
        elif current_section == "justification":
            if not any(clean_header.lower().startswith(x) for x in ["score:", "strengths:", "gaps:"]):
                result["justification"] += " " + line_clean
                
    if not result["strengths"]:
        result["strengths"] = ["Relevant technical background and skills matching requirements"]
    if not result["gaps"]:
        result["gaps"] = ["No major gaps identified"]
    if not result["justification"]:
        result["justification"] = "Resume analyzed and scored based on job requirements."
        
    return result


def batch_score_resumes(resumes_data, job_description):
    """Score multiple resumes efficiently"""
    results = []
    for resume in resumes_data:
        score_result = compute_match_score(resume['text'], job_description)
        results.append({
            "filename": resume['filename'],
            "score": score_result['score'],
            "analysis": score_result
        })
    return sorted(results, key=lambda x: x['score'], reverse=True)
