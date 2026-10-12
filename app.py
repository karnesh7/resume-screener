from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import JSONResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import shutil
import os
import io
import csv
import datetime
from contextlib import asynccontextmanager
from src.resume_parser import (
    extract_text_from_pdf,
    extract_structured_data,
    extract_name
)
from src.llm_scorer import (
    extract_resume_data,
    compute_match_score,
    compute_heuristic_match,
    EXTRACTION_MODEL,
    EVALUATION_MODEL
)
from src.database import SessionLocal, Resume, init_db


def format_time_ago(dt: Optional[datetime.datetime]) -> str:
    """Format a datetime into a human-readable relative time string."""
    if not dt:
        return "Recently"
    now = datetime.datetime.utcnow()
    diff = now - dt
    secs = max(0, int(diff.total_seconds()))
    if secs < 60:
        return "Just now"
    mins = secs // 60
    if mins < 60:
        return f"{mins}m ago"
    hours = mins // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days == 1:
        return "Yesterday"
    if days < 30:
        return f"{days}d ago"
    return dt.strftime("%b %d, %Y")


def repair_pending_resumes():
    """Scan database on startup and re-score any records with pending/failed analysis."""
    try:
        db = SessionLocal()
        pending = db.query(Resume).filter(
            (Resume.justification.like("Analysis pending:%")) |
            (Resume.justification == "") |
            (Resume.justification.is_(None))
        ).all()

        if pending:
            print(f"[DB Startup] Found {len(pending)} resumes with pending evaluation. Re-scoring...")
            jd_text = ""
            if os.path.exists("sample_data/sample_job_description.txt"):
                with open("sample_data/sample_job_description.txt", "r", encoding="utf-8") as f:
                    jd_text = f.read()
            if not jd_text:
                jd_text = "Software Engineer with technical skills in Python, backend development, databases, and containerization."

            for r in pending:
                ext_data = {
                    "candidate_name": r.candidate_name,
                    "skills": r.skills or [],
                    "experience_years": r.experience_years or 0,
                    "education": r.education or "Not specified",
                    "seniority_level": r.seniority_level or "",
                    "work_history_summary": r.work_history_summary or "",
                    "projects_summary": r.projects_summary or "",
                }
                res = compute_match_score(r.raw_text or "", jd_text, extracted=ext_data)
                r.match_score = res["score"]
                r.justification = res["justification"]
                r.strengths = res["strengths"]
                r.gaps = res["gaps"]

            db.commit()
            print("[DB Startup] All pending resumes repaired successfully.")
        db.close()
    except Exception as e:
        print(f"[DB Startup] Auto-repair check error: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure schema is up-to-date and repair any pending resumes
    init_db()
    repair_pending_resumes()
    yield
    # Shutdown


app = FastAPI(
    title="Smart Resume Screener",
    description="AI-powered resume screening using Gemini API",
    version="1.1.0",
    lifespan=lifespan
)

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


@app.get("/health")
async def health_check():
    """
    Diagnostic health check endpoint returning API status, active AI models,
    database connectivity, and record counts.
    """
    db_ok = False
    candidate_count = 0
    try:
        db = SessionLocal()
        candidate_count = db.query(Resume).count()
        db_ok = True
        db.close()
    except Exception as e:
        print(f"[Health] DB Check error: {e}")

    return {
        "status": "healthy" if db_ok else "degraded",
        "api_version": app.version,
        "models": {
            "stage_1_extraction": EXTRACTION_MODEL,
            "stage_2_evaluation": EVALUATION_MODEL,
        },
        "database": {
            "status": "connected" if db_ok else "error",
            "total_resumes": candidate_count,
        },
        "server_time_utc": datetime.datetime.utcnow().isoformat() + "Z"
    }


@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(None),
    resume_text: str = Form(None),
    job_description: str = Form(None),
    job_description_file: UploadFile = File(None)
):
    """
    Upload resume and match with job description.
    Accepts both PDF files and plain text for resume and job description.
    """
    # Validate inputs
    if not file and not resume_text:
        raise HTTPException(status_code=400, detail="Please provide either a resume file or resume text")
    
    if not job_description and not job_description_file:
        raise HTTPException(status_code=400, detail="Please provide either job description text or file")
    
    try:
        # Extract resume text
        if file:
            if not file.filename.endswith('.pdf'):
                raise HTTPException(status_code=400, detail="Only PDF files are supported")
            
            file_path = f"uploads/{file.filename}"
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            resume_text_content = extract_text_from_pdf(file_path)
            filename = file.filename
        else:
            resume_text_content = resume_text
            filename = "text_resume.txt"
        
        # Extract job description text
        if job_description_file:
            jd_file_path = f"uploads/jd_{job_description_file.filename}"
            with open(jd_file_path, "wb") as buffer:
                shutil.copyfileobj(job_description_file.file, buffer)
            
            if job_description_file.filename.endswith('.pdf'):
                job_description_content = extract_text_from_pdf(jd_file_path)
            else:
                with open(jd_file_path, 'r', encoding='utf-8') as f:
                    job_description_content = f.read()
        else:
            job_description_content = job_description
        
        # Validate content
        if not resume_text_content or len(resume_text_content) < 50:
            raise HTTPException(status_code=400, detail="Resume appears empty or too short")
        
        if not job_description_content or len(job_description_content) < 20:
            raise HTTPException(status_code=400, detail="Job description appears empty or too short")
        
        # Stage 1: LLM-based structured extraction
        llm_extracted = extract_resume_data(resume_text_content)

        # Regex-based extraction as fallback for any missing fields
        regex_data = extract_structured_data(resume_text_content)

        # Merge: LLM wins, regex fills gaps
        structured_data = {
            "candidate_name": llm_extracted.get("candidate_name") or extract_name(resume_text_content),
            "skills": llm_extracted.get("skills") or regex_data.get("skills", []),
            "experience_years": llm_extracted.get("experience_years") if llm_extracted.get("experience_years") is not None else regex_data.get("experience_years", 0.0),
            "education": llm_extracted.get("education") or regex_data.get("education", "Not specified"),
            "email": llm_extracted.get("email") or regex_data.get("email", ""),
            "phone": llm_extracted.get("phone") or regex_data.get("phone", ""),
            "seniority_level": llm_extracted.get("seniority_level", ""),
            "work_history_summary": llm_extracted.get("work_history_summary", ""),
            "projects_summary": llm_extracted.get("projects_summary", ""),
        }

        # Stage 2: LLM evaluation — pass extracted dict to skip re-running Stage 1
        match_result = compute_match_score(
            resume_text_content, job_description_content, extracted=structured_data
        )

        candidate_name = structured_data["candidate_name"]
        now = datetime.datetime.utcnow()
        
        # Store in database
        db = SessionLocal()
        resume_entry = Resume(
            filename=filename,
            candidate_name=candidate_name,
            email=structured_data.get("email", ""),
            phone=structured_data.get("phone", ""),
            skills=structured_data["skills"],
            experience_years=structured_data["experience_years"],
            education=structured_data["education"],
            seniority_level=structured_data.get("seniority_level", ""),
            work_history_summary=structured_data.get("work_history_summary", ""),
            projects_summary=structured_data.get("projects_summary", ""),
            raw_text=resume_text_content[:2000],
            match_score=match_result["score"],
            justification=match_result["justification"],
            strengths=match_result["strengths"],
            gaps=match_result["gaps"],
            created_at=now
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
            "created_at": now.isoformat() + "Z",
            "time_ago": "Just now",
            "match_analysis": {
                "score": match_result["score"],
                "justification": match_result["justification"],
                "strengths": match_result["strengths"],
                "gaps": match_result["gaps"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.post("/batch-upload")
async def batch_upload(
    files: List[UploadFile] = File(...),
    job_description: Optional[str] = Form(None),
    job_description_file: Optional[UploadFile] = File(None)
):
    """
    Batch screen multiple resume PDFs against a job description.
    Processes each candidate, stores records in DB, and returns ranked comparison results.
    """
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="Please provide at least one resume PDF file")

    if not job_description and not job_description_file:
        raise HTTPException(status_code=400, detail="Please provide either job description text or file")

    try:
        # Extract job description text
        if job_description_file:
            jd_file_path = f"uploads/jd_{job_description_file.filename}"
            with open(jd_file_path, "wb") as buffer:
                shutil.copyfileobj(job_description_file.file, buffer)
            
            if job_description_file.filename.endswith('.pdf'):
                job_description_content = extract_text_from_pdf(jd_file_path)
            else:
                with open(jd_file_path, 'r', encoding='utf-8') as f:
                    job_description_content = f.read()
        else:
            job_description_content = job_description

        if not job_description_content or len(job_description_content) < 20:
            raise HTTPException(status_code=400, detail="Job description appears empty or too short")

        processed = []
        failed = []

        db = SessionLocal()
        try:
            for file in files:
                filename = file.filename or "uploaded_resume.pdf"
                if not filename.lower().endswith('.pdf'):
                    failed.append({"filename": filename, "error": "Only PDF files are supported"})
                    continue

                file_path = f"uploads/{filename}"
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)

                resume_text_content = extract_text_from_pdf(file_path)
                if not resume_text_content or len(resume_text_content) < 50:
                    failed.append({"filename": filename, "error": "Resume text appears empty or unreadable"})
                    continue

                # Stage 1: LLM Extraction + Regex Fallback
                llm_extracted = extract_resume_data(resume_text_content)
                regex_data = extract_structured_data(resume_text_content)
                structured_data = {
                    "candidate_name": llm_extracted.get("candidate_name") or extract_name(resume_text_content) or filename.replace(".pdf", ""),
                    "skills": llm_extracted.get("skills") or regex_data.get("skills", []),
                    "experience_years": llm_extracted.get("experience_years") if llm_extracted.get("experience_years") is not None else regex_data.get("experience_years", 0.0),
                    "education": llm_extracted.get("education") or regex_data.get("education", "Not specified"),
                    "email": llm_extracted.get("email") or regex_data.get("email", ""),
                    "phone": llm_extracted.get("phone") or regex_data.get("phone", ""),
                    "seniority_level": llm_extracted.get("seniority_level", ""),
                    "work_history_summary": llm_extracted.get("work_history_summary", ""),
                    "projects_summary": llm_extracted.get("projects_summary", ""),
                }

                # Stage 2: Evaluation
                match_result = compute_match_score(
                    resume_text_content, job_description_content, extracted=structured_data
                )

                candidate_name = structured_data["candidate_name"]
                now = datetime.datetime.utcnow()

                resume_entry = Resume(
                    filename=filename,
                    candidate_name=candidate_name,
                    email=structured_data.get("email", ""),
                    phone=structured_data.get("phone", ""),
                    skills=structured_data["skills"],
                    experience_years=structured_data["experience_years"],
                    education=structured_data["education"],
                    seniority_level=structured_data.get("seniority_level", ""),
                    work_history_summary=structured_data.get("work_history_summary", ""),
                    projects_summary=structured_data.get("projects_summary", ""),
                    raw_text=resume_text_content[:2000],
                    match_score=match_result["score"],
                    justification=match_result["justification"],
                    strengths=match_result["strengths"],
                    gaps=match_result["gaps"],
                    created_at=now
                )
                db.add(resume_entry)
                db.commit()
                db.refresh(resume_entry)

                processed.append({
                    "id": resume_entry.id,
                    "filename": filename,
                    "candidate_name": candidate_name,
                    "score": round(match_result["score"], 2),
                    "structured_data": structured_data,
                    "match_analysis": {
                        "score": match_result["score"],
                        "justification": match_result["justification"],
                        "strengths": match_result["strengths"],
                        "gaps": match_result["gaps"]
                    },
                    "time_ago": "Just now",
                    "created_at": now.isoformat() + "Z"
                })
        finally:
            db.close()

        ranked_candidates = sorted(processed, key=lambda c: c["score"], reverse=True)

        return {
            "success": True,
            "total_uploaded": len(files),
            "total_processed": len(processed),
            "total_failed": len(failed),
            "candidates": ranked_candidates,
            "failed_files": failed
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch processing error: {str(e)}")


@app.get("/shortlisted")
async def get_shortlisted(min_score: float = 6.0):
    """
    Get shortlisted candidates above threshold score.
    
    - **min_score**: Minimum match score (default: 6.0)
    """
    db = SessionLocal()
    candidates = (
        db.query(Resume)
        .filter(Resume.match_score >= min_score)
        .order_by(Resume.match_score.desc(), Resume.id.desc())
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
                "skills": c.skills or [],
                "experience_years": c.experience_years or 0,
                "education": c.education or "Not specified",
                "seniority_level": c.seniority_level or "",
                "work_history_summary": c.work_history_summary or "",
                "projects_summary": c.projects_summary or "",
                "email": c.email or "",
                "phone": c.phone or "",
                "justification": c.justification,
                "strengths": (c.strengths or [])[:3],
                "gaps": (c.gaps or [])[:3],
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "time_ago": format_time_ago(c.created_at)
            }
            for c in candidates
        ]
    }


@app.get("/export-csv")
async def export_csv(min_score: float = 0.0):
    """
    Export ranked candidates report as downloadable CSV.
    Optionally filters by minimum match score.
    """
    db = SessionLocal()
    candidates = (
        db.query(Resume)
        .filter(Resume.match_score >= min_score)
        .order_by(Resume.match_score.desc(), Resume.id.desc())
        .all()
    )
    db.close()

    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

    # Header row
    writer.writerow([
        "Rank",
        "Candidate Name",
        "Match Score",
        "Seniority Level",
        "Experience (Years)",
        "Education",
        "Email",
        "Phone",
        "Skills",
        "Strengths",
        "Gaps",
        "AI Justification",
        "Filename",
        "Screened Date"
    ])

    for rank, c in enumerate(candidates, start=1):
        skills_str = ", ".join(c.skills) if isinstance(c.skills, list) else str(c.skills or "")
        strengths_str = "; ".join(c.strengths) if isinstance(c.strengths, list) else str(c.strengths or "")
        gaps_str = "; ".join(c.gaps) if isinstance(c.gaps, list) else str(c.gaps or "")
        screened_date = c.created_at.strftime("%Y-%m-%d %H:%M:%S UTC") if c.created_at else "N/A"

        writer.writerow([
            rank,
            c.candidate_name or "Unknown",
            f"{c.match_score:.1f}" if c.match_score is not None else "0.0",
            c.seniority_level or "N/A",
            f"{c.experience_years:.1f}" if c.experience_years else "0",
            c.education or "Not specified",
            c.email or "",
            c.phone or "",
            skills_str,
            strengths_str,
            gaps_str,
            c.justification or "",
            c.filename or "",
            screened_date
        ])

    csv_data = output.getvalue()
    timestamp_str = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"candidates_screening_report_{timestamp_str}.csv"

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": "text/csv; charset=utf-8"
        }
    )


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
        "skills": resume.skills or [],
        "experience_years": resume.experience_years,
        "education": resume.education,
        "seniority_level": resume.seniority_level or "",
        "work_history_summary": resume.work_history_summary or "",
        "projects_summary": resume.projects_summary or "",
        "email": resume.email or "",
        "phone": resume.phone or "",
        "justification": resume.justification,
        "strengths": resume.strengths or [],
        "gaps": resume.gaps or [],
        "created_at": resume.created_at.isoformat() if resume.created_at else None,
        "time_ago": format_time_ago(resume.created_at)
    }


@app.post("/reanalyze-all")
async def reanalyze_all(job_description: Optional[str] = Form(None)):
    """Re-evaluate all resumes against a provided or default job description."""
    db = SessionLocal()
    resumes = db.query(Resume).all()
    
    jd_text = job_description
    if not jd_text and os.path.exists("sample_data/sample_job_description.txt"):
        with open("sample_data/sample_job_description.txt", "r", encoding="utf-8") as f:
            jd_text = f.read()
    if not jd_text:
        jd_text = "Software Engineer with Python, backend frameworks, relational databases, and containerization experience."
    
    updated = []
    for r in resumes:
        ext_data = {
            "candidate_name": r.candidate_name,
            "skills": r.skills or [],
            "experience_years": r.experience_years or 0,
            "education": r.education or "Not specified",
            "seniority_level": r.seniority_level or "",
            "work_history_summary": r.work_history_summary or "",
            "projects_summary": r.projects_summary or "",
        }
        res = compute_match_score(r.raw_text or "", jd_text, extracted=ext_data)
        r.match_score = res["score"]
        r.justification = res["justification"]
        r.strengths = res["strengths"]
        r.gaps = res["gaps"]
        updated.append({"id": r.id, "candidate_name": r.candidate_name, "score": r.match_score})
    
    db.commit()
    db.close()
    return {"success": True, "reanalyzed_count": len(updated), "candidates": updated}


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
