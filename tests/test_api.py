import unittest
from fastapi.testclient import TestClient
from app import app


class TestFastAPIEndpoints(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn(data["status"], ("healthy", "degraded"))
        self.assertIn("models", data)
        self.assertIn("stage_1_extraction", data["models"])
        self.assertIn("stage_2_evaluation", data["models"])
        self.assertIn("database", data)
        self.assertIn("server_time_utc", data)

    def test_frontend_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ResumeAI", response.text)
        self.assertIn("Candidate Leaderboard", response.text
)
        self.assertIn("Export CSV", response.text)

    def test_shortlisted_endpoint(self):
        response = self.client.get("/shortlisted?min_score=0.0")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("total_shortlisted", data)
        self.assertIn("candidates", data)
        self.assertIsInstance(data["candidates"], list)

    def test_export_csv_endpoint(self):
        response = self.client.get("/export-csv?min_score=0.0")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response.headers.get("content-type", ""))
        self.assertIn("Rank,Candidate Name", response.text)

    def test_resume_not_found(self):
        response = self.client.get("/resume/999999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Resume not found")

    def test_upload_validation_errors(self):
        response = self.client.post("/upload-resume", data={})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
