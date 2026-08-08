from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import JSONResponse, HTMLResponse  # Add HTMLResponse here
from fastapi.staticfiles import StaticFiles  # Add this
from fastapi.templating import Jinja2Templates  # Add this
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import shutil
import os
from resume_parser import (
    extract_text_from_pdf,
    extract_structured_data,
    extract_name
)
from llm_scorer import extract_resume_data, compute_match_score
from database import SessionLocal, Resume

app = FastAPI(
    title="Smart Resume Screener",
    description="AI-powered resume screening using Gemini API",
    version="1.0.0"
)

# ADD THESE 2 LINES HERE ↓
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the frontend"""
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(None),  # Optional file
    resume_text: str = Form(None),  # Optional text
    job_description: str = Form(None),  # Optional text
    job_description_file: UploadFile = File(None)  # Optional file
):
    """
    Upload resume and match with job description
    Accepts both PDF files and plain text for resume and job description
    """
    
    # Validate inputs
    if not file and not resume_text:
        raise HTTPException(status_code=400, detail="Please provide either a resume file or resume text")
    
    if not job_description and not job_description_file:
        raise HTTPException(status_code=400, detail="Please provide either job description text or file")
    
    try:
        # Extract resume text
        if file:
            # Handle PDF file
            if not file.filename.endswith('.pdf'):
                raise HTTPException(status_code=400, detail="Only PDF files are supported")
            
            file_path = f"uploads/{file.filename}"
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            resume_text_content = extract_text_from_pdf(file_path)
            filename = file.filename
        else:
            # Handle plain text
            resume_text_content = resume_text
            filename = "text_resume.txt"
        
        # Extract job description text
        if job_description_file:
            # Handle JD file
            jd_file_path = f"uploads/jd_{job_description_file.filename}"
            with open(jd_file_path, "wb") as buffer:
                shutil.copyfileobj(job_description_file.file, buffer)
            
            if job_description_file.filename.endswith('.pdf'):
                job_description_content = extract_text_from_pdf(jd_file_path)
            else:
                # Plain text file
                with open(jd_file_path, 'r', encoding='utf-8') as f:
                    job_description_content = f.read()
        else:
            # Use text input
            job_description_content = job_description
        
        # Validate content
        if not resume_text_content or len(resume_text_content) < 50:
            raise HTTPException(status_code=400, detail="Resume appears empty or too short")
        
        if not job_description_content or len(job_description_content) < 20:
            raise HTTPException(status_code=400, detail="Job description appears empty or too short")
        
        # Stage 1: LLM-based structured extraction (fast, cheap model)
        llm_extracted = extract_resume_data(resume_text_content)

        # Regex-based extraction as fallback for any missing fields
        regex_data = extract_structured_data(resume_text_content)

        # Merge: LLM wins, regex fills gaps
        structured_data = {
            "skills": llm_extracted.get("skills") or regex_data["skills"],
            "experience_years": llm_extracted.get("experience_years") or regex_data["experience_years"],
            "education": llm_extracted.get("education") or regex_data["education"],
            "email": llm_extracted.get("email") or regex_data.get("email", ""),
            "phone": llm_extracted.get("phone") or regex_data.get("phone", ""),
            "seniority_level": llm_extracted.get("seniority_level", ""),
            "work_history_summary": llm_extracted.get("work_history_summary", ""),
            "projects_summary": llm_extracted.get("projects_summary", ""),
        }

        # Stage 2: LLM evaluation — pass extracted dict to skip re-running Stage 1
        match_result = compute_match_score(
            resume_text_content, job_description_content, extracted=llm_extracted
        )

        # Candidate name: prefer LLM extraction, fall back to regex
        candidate_name = llm_extracted.get("candidate_name") or extract_name(resume_text_content)
        
        # Store in database
        db = SessionLocal()
        resume_entry = Resume(
            filename=filename,
            candidate_name=candidate_name,
            skills=structured_data["skills"],
            experience_years=structured_data["experience_years"],
            education=structured_data["education"],
            raw_text=resume_text_content[:1000],
            match_score=match_result["score"],
            justification=match_result["justification"],
            strengths=match_result["strengths"],
            gaps=match_result["gaps"]
        )
        db.add(resume_entry)
        db.commit()
        db.refresh(resume_entry)
        resume_id = resume_entry.id
        db.close()
        
        return {
            "success": True,
            "resume_id": resume_id,
            "candidate_name": candidate_name,
            "filename": filename,
            "structured_data": structured_data,
            "match_analysis": {
                "score": match_result["score"],
                "justification": match_result["justification"],
                "strengths": match_result["strengths"],
                "gaps": match_result["gaps"]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.get("/shortlisted")
async def get_shortlisted(min_score: float = 6.0):
    """
    Get shortlisted candidates above threshold score
    
    - **min_score**: Minimum match score (default: 6.0)
    """
    db = SessionLocal()
    candidates = (
        db.query(Resume)
        .filter(Resume.match_score >= min_score)
        .order_by(Resume.match_score.desc())
        .all()
    )
    db.close()
    
    return {
        "total_shortlisted": len(candidates),
        "min_score": min_score,
        "candidates": [
            {
                "id": c.id,
                "candidate_name": c.candidate_name,
                "filename": c.filename,
                "score": round(c.match_score, 2),
                "skills": c.skills,
                "experience_years": c.experience_years,
                "education": c.education,
                "justification": c.justification,
                "strengths": c.strengths[:3]  # Top 3 strengths
            }
            for c in candidates
        ]
    }


@app.get("/resume/{resume_id}")
async def get_resume_details(resume_id: int):
    """Get detailed analysis of a specific resume"""
    db = SessionLocal()
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    db.close()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return {
        "id": resume.id,
        "candidate_name": resume.candidate_name,
        "filename": resume.filename,
        "score": resume.match_score,
        "skills": resume.skills,
        "experience_years": resume.experience_years,
        "education": resume.education,
        "justification": resume.justification,
        "strengths": resume.strengths,
        "gaps": resume.gaps
    }


@app.delete("/reset")
async def reset_database():
    """Reset database (for testing only)"""
    db = SessionLocal()
    db.query(Resume).delete()
    db.commit()
    db.close()
    return {"message": "Database reset successful"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
