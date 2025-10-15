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
from llm_scorer import compute_match_score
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
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(...), 
    job_description: str = Form(...)
):
    """
    Upload resume and match with job description
    
    - **file**: PDF resume file
    - **job_description**: Job description text
    
    Returns match score, justification, strengths, and gaps
    """
    
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    # Save uploaded file
    file_path = f"uploads/{file.filename}"
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")
    
    try:
        # Extract text from PDF
        resume_text = extract_text_from_pdf(file_path)
        
        if not resume_text or len(resume_text) < 50:
            raise HTTPException(status_code=400, detail="Resume appears empty or unreadable")
        
        # Extract structured data
        structured_data = extract_structured_data(resume_text)
        
        # Compute LLM match score using Gemini
        match_result = compute_match_score(resume_text, job_description)
        
        # Extract candidate name
        candidate_name = extract_name(resume_text)
        
        # Store in database
        db = SessionLocal()
        resume_entry = Resume(
            filename=file.filename,
            candidate_name=candidate_name,
            skills=structured_data["skills"],
            experience_years=structured_data["experience_years"],
            education=structured_data["education"],
            raw_text=resume_text[:1000],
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
            "filename": file.filename,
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
