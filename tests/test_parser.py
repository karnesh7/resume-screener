import unittest
from src.resume_parser import (
    extract_skills,
    extract_experience,
    extract_education,
    extract_email,
    extract_phone,
    extract_name,
    extract_structured_data
)


class TestResumeParser(unittest.TestCase):

    def test_extract_skills(self):
        sample_text = """
        Proficient in Python, JavaScript, TypeScript, and Go.
        Experienced with React, FastAPI, Django, and Docker on AWS and Kubernetes.
        Skilled in PostgreSQL, Redis, and PyTorch for Machine Learning.
        """
        skills = extract_skills(sample_text)
        self.assertIn("Python", skills)
        self.assertIn("FastAPI", skills)
        self.assertIn("Docker", skills)
        self.assertIn("AWS", skills)
        self.assertIn("PostgreSQL", skills)
        self.assertIn("PyTorch", skills)

    def test_extract_experience_explicit(self):
        sample_text = "Senior Backend Engineer with 5+ years of experience in Python and cloud microservices."
        exp = extract_experience(sample_text)
        self.assertEqual(exp, 5)

    def test_extract_experience_date_ranges(self):
        sample_text = """
        Software Engineer
        TechCorp Inc. (2019 - 2023)
        Developed high-throughput APIs.
        """
        exp = extract_experience(sample_text)
        self.assertGreaterEqual(exp, 4)

    def test_extract_education(self):
        sample_bachelor = "Bachelor of Science in Computer Science, State University, 2021"
        self.assertEqual(extract_education(sample_bachelor), "Bachelor's")

        sample_master = "Master of Science (M.S.) in Artificial Intelligence, Tech University"
        self.assertEqual(extract_education(sample_master), "Master's")

        sample_phd = "Ph.D. in Machine Learning and Computer Vision"
        self.assertEqual(extract_education(sample_phd), "PhD")

        sample_none = "Self-taught programmer with various portfolio projects."
        self.assertEqual(extract_education(sample_none), "Not specified")

    def test_extract_email_and_phone(self):
        sample_text = """
        Jane Doe
        Email: jane.doe@example.com
        Phone: +1 555-123-4567
        """
        self.assertEqual(extract_email(sample_text), "jane.doe@example.com")
        self.assertIn("555", extract_phone(sample_text))

    def test_extract_name(self):
        sample_text = """Johnathan Smith
Senior Full-Stack Developer
Email: johnathan@example.com
"""
        name = extract_name(sample_text)
        self.assertEqual(name, "Johnathan Smith")

    def test_extract_structured_data(self):
        sample_text = """
        Alex Rivera
        alex.rivera@techdomain.org | (555) 987-6543
        Education: Master of Science in Data Science
        Experience: 4 years of experience in Python, Pandas, and Scikit-Learn.
        """
        data = extract_structured_data(sample_text)
        self.assertIn("Python", data["skills"])
        self.assertEqual(data["education"], "Master's")
        self.assertEqual(data["email"], "alex.rivera@techdomain.org")
        self.assertEqual(data["experience_years"], 4)


if __name__ == "__main__":
    unittest.main()
