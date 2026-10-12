try:
    import pymupdf as fitz
except ImportError:
    import fitz
import re
from typing import Dict, List
import datetime

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF with error handling"""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        doc.close()
        return text.strip()
    except Exception as e:
        raise ValueError(f"Error extracting PDF: {str(e)}")


def extract_structured_data(text: str) -> Dict:
    """Extract skills, experience, education using patterns"""
    return {
        "skills": extract_skills(text),
        "experience_years": extract_experience(text),
        "education": extract_education(text),
        "email": extract_email(text),
        "phone": extract_phone(text)
    }


def extract_skills(text: str) -> List[str]:
    """Extract technical skills using word boundary matching"""
    skill_definitions = [
        # Programming languages
        ('Python', r'\bpython\b'),
        ('Java', r'\bjava\b'),
        ('JavaScript', r'\b(?:javascript|js)\b'),
        ('TypeScript', r'\b(?:typescript|ts)\b'),
        ('C/C++', r'\bc\+\+\b|\bc\/c\+\+\b'),
        ('C#', r'\bc#\b'),
        ('Go', r'\b(?:golang|go)\b'),
        ('Rust', r'\brust\b'),
        ('Ruby', r'\bruby\b'),
        ('PHP', r'\bphp\b'),
        ('Swift', r'\bswift\b'),
        ('Kotlin', r'\bkotlin\b'),
        ('SQL', r'\bsql\b'),
        ('R', r'\br\b'),
        ('HTML/CSS', r'\bhtml\b|\bcss\b|\bhtml\/css\b'),
        # Web Frameworks
        ('React', r'\breact(?:\.?js)?\b'),
        ('Angular', r'\bangular\b'),
        ('Vue', r'\bvue(?:\.?js)?\b'),
        ('Node.js', r'\bnode(?:\.?js)?\b'),
        ('Express', r'\bexpress(?:\.?js)?\b'),
        ('Django', r'\bdjango\b'),
        ('Flask', r'\bflask\b'),
        ('FastAPI', r'\bfastapi\b'),
        ('Spring', r'\bspring(?:\s+boot)?\b'),
        ('ASP.NET', r'\basp\.net\b'),
        ('Material-UI', r'\bmaterial-ui\b|\bmui\b'),
        ('WordPress', r'\bwordpress\b'),
        # Databases & Storage
        ('PostgreSQL', r'\b(?:postgresql|postgres)\b'),
        ('MySQL', r'\bmysql\b'),
        ('MongoDB', r'\bmongodb\b'),
        ('Redis', r'\bredis\b'),
        ('SQLite', r'\bsqlite\b'),
        ('DynamoDB', r'\bdynamodb\b'),
        # Cloud & DevOps
        ('AWS', r'\baws\b|\bamazon\s+web\s+services\b'),
        ('Azure', r'\bazure\b|\bmicrosoft\s+azure\b'),
        ('GCP', r'\b(?:gcp|google\s+cloud(?:\s+platform)?)\b'),
        ('Docker', r'\bdocker\b'),
        ('Kubernetes', r'\b(?:kubernetes|k8s)\b'),
        ('CI/CD', r'\bci\s*\/\s*cd\b|\btravis\s*ci\b'),
        ('Git', r'\bgit\b'),
        ('Linux', r'\blinux\b'),
        ('Celery', r'\bcelery\b'),
        ('Maven', r'\bmaven\b'),
        # Data Science & ML & AI
        ('Machine Learning', r'\bmachine\s+learning\b|\bml\b'),
        ('Deep Learning', r'\bdeep\s+learning\b|\bdl\b'),
        ('TensorFlow', r'\btensorflow\b'),
        ('PyTorch', r'\bpytorch\b'),
        ('Keras', r'\bkeras\b'),
        ('Scikit-Learn', r'\b(?:scikit-learn|sklearn)\b'),
        ('Pandas', r'\bpandas\b'),
        ('NumPy', r'\bnumpy\b'),
        ('Matplotlib', r'\bmatplotlib\b'),
        ('Data Analysis', r'\bdata\s+analysis\b'),
        ('CNN', r'\bcnn\b|\bconvolutional\b'),
        ('Selenium', r'\bselenium\b'),
        # Architecture & Methodologies & Tools
        ('REST API', r'\brest(?:ful)?\s+api\b|\brest\s+apis?\b'),
        ('GraphQL', r'\bgraphql\b'),
        ('Microservices', r'\bmicroservices\b'),
        ('Agile', r'\bagile\b'),
        ('Scrum', r'\bscrum\b'),
        ('JUnit', r'\bjunit\b'),
        ('VS Code', r'\bvs\s*code\b|\bvisual\s*studio\s*code\b'),
        ('Visual Studio', r'\bvisual\s*studio\b'),
        ('PyCharm', r'\bpycharm\b'),
        ('IntelliJ', r'\bintellij\b'),
        ('Eclipse', r'\beclipse\b'),
    ]
    
    found = []
    for skill_name, pattern in skill_definitions:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill_name)
    return found


def extract_experience(text: str) -> int:
    """Extract years of experience from explicit mentions or date ranges"""
    # 1. Check explicit patterns: "X+ years of experience", "X yrs exp", etc.
    explicit_patterns = [
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)(?:\s*of)?\s*(?:experience|exp)?',
        r'experience[:\s]+(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)'
    ]
    for pattern in explicit_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                val = float(match.group(1))
                if 0 < val <= 45:
                    return round(val)
            except ValueError:
                pass
                
    # 2. Extract employment date intervals (e.g. 2018 – 2022, 2020 - Present)
    current_year = datetime.datetime.now().year
    year_range_pattern = r'\b(20\d\d|19\d\d)\s*(?:–|-|to)\s*(present|current|now|20\d\d)\b'
    matches = re.findall(year_range_pattern, text, re.IGNORECASE)
    
    if matches:
        earliest_start = current_year
        latest_end = 0
        for start_str, end_str in matches:
            start_yr = int(start_str)
            if end_str.lower() in ('present', 'current', 'now'):
                end_yr = current_year
            else:
                end_yr = int(end_str)
                
            if 1990 <= start_yr <= end_yr:
                earliest_start = min(earliest_start, start_yr)
                latest_end = max(latest_end, end_yr)
                
        if latest_end > 0 and earliest_start < current_year:
            return max(0, min(latest_end - earliest_start, 40))
            
    return 0


def extract_education(text: str) -> str:
    """Extract highest education degree using word boundaries"""
    degrees = [
        ("PhD", r'\b(?:ph\.?d|doctorate|doctor\s+of\s+philosophy)\b'),
        ("Master's", r'\b(?:master(?:[\'’]s)?|m\.?tech|mba|m\.?s\b|m\.?sc)\b'),
        ("Bachelor's", r'\b(?:bachelor(?:[\'’]s)?|b\.?tech|b\.?e\b|b\.?sc|b\.?a\b)\b'),
        ("Associate's", r'\b(?:associate(?:[\'’]s)?|a\.?a\b|a\.?s\b)\b'),
        ("Diploma", r'\b(?:diploma|high\s+school)\b')
    ]
    
    for degree_name, pattern in degrees:
        if re.search(pattern, text, re.IGNORECASE):
            return degree_name
    
    return "Not specified"


def extract_email(text: str) -> str:
    """Extract email address"""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    match = re.search(email_pattern, text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    """Extract phone number"""
    phone_patterns = [
        r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        r'\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b',
        r'\b\d{10}\b'
    ]
    
    for pattern in phone_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    
    return ""


def extract_name(text: str) -> str:
    """Extract candidate name cleanly from top lines"""
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    for line in lines[:10]:
        clean = re.sub(r'[^A-Za-z\s\.\-]', '', line).strip()
        words = clean.split()
        if 1 <= len(words) <= 4 and 2 <= len(clean) <= 40:
            lower = clean.lower()
            ignored_keywords = [
                'resume', 'curriculum', 'vitae', 'profile', 'education', 
                'experience', 'email', 'phone', 'contact', 'summary', 
                'skills', 'objective', 'page', 'linkedin', 'github'
            ]
            if not any(k in lower for k in ignored_keywords):
                return clean
    return "Unknown Candidate"
