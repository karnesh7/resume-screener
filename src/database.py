import os
import datetime
import sqlite3
from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, DateTime, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    candidate_name = Column(String)
    email = Column(String, default="")
    phone = Column(String, default="")
    skills = Column(JSON)
    experience_years = Column(Float, default=0.0)
    education = Column(String)
    seniority_level = Column(String, default="")
    work_history_summary = Column(String, default="")
    projects_summary = Column(String, default="")
    raw_text = Column(String)
    match_score = Column(Float)
    justification = Column(String)
    strengths = Column(JSON)
    gaps = Column(JSON)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "resumes.db")
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initializes tables and auto-migrates missing columns if database already exists."""
    Base.metadata.create_all(bind=engine)
    
    # Auto-migration for existing SQLite database
    try:
        with engine.connect() as conn:
            cursor = conn.connection.cursor()
            cursor.execute("PRAGMA table_info(resumes)")
            existing_cols = {row[1] for row in cursor.fetchall()}
            
            column_definitions = {
                "email": "VARCHAR",
                "phone": "VARCHAR",
                "seniority_level": "VARCHAR",
                "work_history_summary": "TEXT",
                "projects_summary": "TEXT",
                "created_at": "DATETIME",
            }
            
            for col_name, col_type in column_definitions.items():
                if col_name not in existing_cols:
                    print(f"[DB Migration] Adding missing column '{col_name}' ({col_type}) to resumes table.")
                    cursor.execute(f"ALTER TABLE resumes ADD COLUMN {col_name} {col_type}")
                    if col_name == "created_at":
                        cursor.execute("UPDATE resumes SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
            conn.connection.commit()
    except Exception as e:
        print(f"[DB Migration Error] {e}")

# Run schema setup
init_db()
