import os
import requests

BASE_URL = "http://localhost:8000"

def test_upload():
    jd_path = "sample_data/sample_job_description.txt" if os.path.exists("sample_data/sample_job_description.txt") else "sample_job_description.txt"
    with open('sample_data/resume_1.pdf', 'rb') as f_pdf, open(jd_path, 'r', encoding='utf-8') as f_jd:
        files = {'file': f_pdf}
        data = {'job_description': f_jd.read()}
        response = requests.post(f'{BASE_URL}/upload-resume', files=files, data=data)
        print("Upload Response:", response.json())

def test_shortlisted():
    response = requests.get(f'{BASE_URL}/shortlisted?min_score=6.0')
    print("Shortlisted:", response.json())

if __name__ == "__main__":
    test_upload()
    test_shortlisted()

