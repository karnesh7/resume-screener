import fitz  # PyMuPDF
import re
from typing import Dict, List

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF with error handling"""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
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
    """Extract technical skills using comprehensive keyword list"""
    # Expanded skill keywords for better matching
    skill_keywords = [
        # Programming languages
        'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'ruby',
        'php', 'swift', 'kotlin', 'go', 'rust', 'scala',
        # Web frameworks
        'react', 'angular', 'vue', 'node.js', 'express', 'django', 'flask',
        'fastapi', 'spring', 'asp.net',
        # Databases
        'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'dynamodb',
        'oracle', 'cassandra',
        # Cloud & DevOps
        'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'ci/cd',
        'terraform', 'ansible',
        # Data Science & ML
        'machine learning', 'deep learning', 'tensorflow', 'pytorch',
        'scikit-learn', 'pandas', 'numpy', 'data analysis',
        # Other
        'git', 'agile', 'scrum', 'rest api', 'microservices', 'graphql'
    ]
    
    found_skills = []
    text_lower = text.lower()
    
    for skill in skill_keywords:
        if skill in text_lower:
            found_skills.append(skill.title())
    
    return list(set(found_skills))  # Remove duplicates


def extract_experience(text: str) -> int:
    """Extract years of experience from text"""
    patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'experience[:\s]+(\d+)\+?\s*years?',
        r'(\d+)\+?\s*yrs?\s*experience'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return 0


def extract_education(text: str) -> str:
    """Extract highest education degree"""
    degrees = {
        'phd': 'PhD',
        'ph.d': 'PhD',
        'doctorate': 'PhD',
        'master': 'Master\'s',
        'm.tech': 'M.Tech',
        'mtech': 'M.Tech',
        'mba': 'MBA',
        'ms': 'Master\'s',
        'bachelor': 'Bachelor\'s',
        'b.tech': 'B.Tech',
        'btech': 'B.Tech',
        'be': 'B.E.',
        'b.e': 'B.E.',
        'bsc': 'B.Sc',
        'b.sc': 'B.Sc'
    }
    
    text_lower = text.lower()
    for key, value in degrees.items():
        if key in text_lower:
            return value
    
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
        r'\d{10}'
    ]
    
    for pattern in phone_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    
    return ""


def extract_name(text: str) -> str:
    """Simple name extraction from first non-empty line"""
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    if lines:
        first_line = lines[0]
        # Basic validation: name shouldn't be too long or contain too many special chars
        if len(first_line) < 50 and first_line.replace(' ', '').isalpha():
            return first_line
    return "Unknown Candidate"
