from google import genai
from google.genai import types
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize Gemini client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def compute_match_score(resume_text, job_description):
    """Use Gemini to compute match score with structured output"""
    
    # Optimized prompt for Gemini
    prompt = f"""You are an expert HR recruiter analyzing candidate-job fit. Analyze the resume against the job description.

Job Description:
{job_description}

Resume:
{resume_text[:3000]}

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

    # Call Gemini API with optimal settings
    response = client.models.generate_content(
        model='gemini-2.5-flash',  # Latest fast model
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.3,  # Low temp for consistency
            max_output_tokens=600,
            top_p=0.95
        )
    )
    
    return parse_llm_response(response.text)


def compute_match_score_structured(resume_text, job_description):
    """Alternative: Use Pydantic for structured JSON output"""
    from pydantic import BaseModel
    from typing import List
    
    class MatchAnalysis(BaseModel):
        score: float
        justification: str
        strengths: List[str]
        gaps: List[str]
    
    prompt = f"""Analyze this resume against the job description and provide a match analysis.

Job Description: {job_description}

Resume: {resume_text[:3000]}

Rate the candidate's fit from 1-10, explain why, list their key strengths for this role, and identify gaps."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type='application/json',
            response_schema=MatchAnalysis,
            temperature=0.3
        )
    )
    
    import json
    return json.loads(response.text)


def parse_llm_response(response_text):
    """Parse Gemini response into structured format"""
    lines = response_text.strip().split('\n')
    result = {
        "score": 0.0,
        "justification": "",
        "strengths": [],
        "gaps": []
    }
    
    current_section = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if line.lower().startswith("score:"):
            # Extract score (handle formats like "Score: 8/10" or "Score: 8")
            score_text = line.split(":", 1)[1].strip()
            score_num = score_text.split("/")[0].strip()
            try:
                result["score"] = float(score_num)
            except:
                result["score"] = 7.0  # Default fallback
                
        elif line.lower().startswith("justification:"):
            result["justification"] = line.split(":", 1)[1].strip()
            current_section = "justification"
            
        elif line.lower().startswith("strengths:"):
            current_section = "strengths"
            
        elif line.lower().startswith("gaps:"):
            current_section = "gaps"
            
        elif line.startswith("-") or line.startswith("•"):
            clean_line = line.lstrip("-•").strip()
            if current_section == "strengths":
                result["strengths"].append(clean_line)
            elif current_section == "gaps":
                result["gaps"].append(clean_line)
        elif current_section == "justification" and not line.startswith(("Score:", "Strengths:", "Gaps:")):
            result["justification"] += " " + line
    
    # Ensure we have at least one strength and gap
    if not result["strengths"]:
        result["strengths"] = ["Analysis pending"]
    if not result["gaps"]:
        result["gaps"] = ["None identified"]
    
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
