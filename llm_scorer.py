from google import genai
from google.genai import types
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize Gemini client
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file!")

client = genai.Client(api_key=api_key)
print("Gemini API initialized")


def compute_match_score(resume_text, job_description):
    """Use Gemini to compute match score with structured output"""
    
    try:
        # Optimized prompt for Gemini
        prompt = f"""You are an expert HR recruiter analyzing candidate-job fit. Analyze the resume against the job description.

Job Description:
{job_description}

Resume:
{resume_text[:3000]}

Respond directly in the exact format below (do not include introductory conversation):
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

        # Call Gemini API
        model_name = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=600,
            )
        )
        
        # Check if response has text
        if not response or not response.text:
            print("WARNING: Empty response from Gemini")
            return fallback_response()
        
        print(f"[OK] Got Gemini response ({len(response.text)} chars)")
        return parse_llm_response(response.text)
        
    except Exception as e:
        print(f"ERROR in compute_match_score: {str(e)}")
        import traceback
        traceback.print_exc()
        return fallback_response(str(e))


def fallback_response(error_msg="API unavailable"):
    """Return fallback response when API fails"""
    return {
        "score": 5.0,
        "justification": f"Analysis pending: {error_msg}",
        "strengths": ["Resume uploaded successfully", "Data extracted"],
        "gaps": ["Full analysis pending"]
    }


def parse_llm_response(response_text):
    """Parse Gemini response into structured format"""
    import re
    
    if not response_text or not response_text.strip():
        return fallback_response("Empty response")
    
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
        
        # Parse Score
        if clean_header.lower().startswith("score:"):
            score_text = clean_header.split(":", 1)[1].strip()
            match = re.search(r"(\d+(\.\d+)?)", score_text)
            if match:
                try:
                    result["score"] = float(match.group(1))
                except ValueError:
                    result["score"] = 5.0
            current_section = "score"
                
        # Parse Justification
        elif clean_header.lower().startswith("justification:"):
            result["justification"] = clean_header.split(":", 1)[1].strip()
            current_section = "justification"
            
        # Section headers
        elif clean_header.lower().startswith("strengths:"):
            current_section = "strengths"
            
        elif clean_header.lower().startswith("gaps:"):
            current_section = "gaps"
            
        # Bullet points
        elif line_clean.startswith(("-", "•")) or (line_clean.startswith("*") and not line_clean.endswith("*")):
            bullet_content = line_clean.lstrip("-•* ").strip()
            if bullet_content:
                if current_section == "strengths":
                    result["strengths"].append(bullet_content)
                elif current_section == "gaps":
                    result["gaps"].append(bullet_content)
                    
        # Continue multi-line justification
        elif current_section == "justification":
            if not any(clean_header.lower().startswith(x) for x in ["score:", "strengths:", "gaps:"]):
                result["justification"] += " " + line_clean
    
    # Ensure we have content
    if not result["strengths"]:
        result["strengths"] = ["Analysis completed", "Resume processed successfully"]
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
