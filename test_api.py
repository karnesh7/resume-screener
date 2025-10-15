import requests

BASE_URL = "http://localhost:8000"

def test_upload():
    files = {'file': open('sample_data/Jake_s_Resume.pdf', 'rb')}
    data = {'job_description': open('sample_job_description.txt').read()}
    
    response = requests.post(f'{BASE_URL}/upload-resume', files=files, data=data)
    print("Upload Response:", response.json())

def test_shortlisted():
    response = requests.get(f'{BASE_URL}/shortlisted?min_score=6.0')
    print("Shortlisted:", response.json())

if __name__ == "__main__":
    test_upload()
    test_shortlisted()
