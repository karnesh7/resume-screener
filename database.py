from sqlalchemy import create_engine, Column, Integer, String, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    candidate_name = Column(String)
    skills = Column(JSON)
    experience_years = Column(Integer)
    education = Column(String)
    raw_text = Column(String)
    match_score = Column(Float)
    justification = Column(String)
    strengths = Column(JSON)
    gaps = Column(JSON)

engine = create_engine("sqlite:///./resumes.db")
Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(bind=engine)
