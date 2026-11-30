import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from database.models import db

with patch.object(db, "create_all"):
    from app import app


class AimlRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        )
        with app.app_context():
            for engine in db.engines.values():
                engine.dispose()
            db.engines[None] = create_engine(
                "sqlite://",
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
            db.create_all()

    def setUp(self):
        self.client = app.test_client()

    def test_learning_hub_renders_without_login(self):
        response = self.client.get("/aiml")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Learning Hub", response.data)
        self.assertIn(b"AI ethics", response.data)

    def test_association_endpoint_returns_computed_rules(self):
        response = self.client.post(
            "/api/aiml/association",
            json={"min_support": 0.2, "min_confidence": 0.5, "recommend_for": "bread"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body["algorithm_comparison"]["itemset_counts_match"])

    def test_complexity_endpoint_runs_the_evaluation_experiment(self):
        response = self.client.post("/api/aiml/complexity", json={})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["points"]), 8)

    def test_invalid_lab_input_returns_a_client_error(self):
        response = self.client.post(
            "/api/aiml/clustering",
            json={"algorithm": "invalid", "features": ["alcohol", "flavanoids"]},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_registration_and_sign_in_work(self):
        form = {
            "name": "Demo User",
            "email": "demo@example.test",
            "password": "demo-pass-123",
        }
        registered = self.client.post("/register", data=form)
        self.assertEqual(registered.status_code, 302)
        self.assertIn("/digital-twin", registered.headers["Location"])
        self.client.get("/logout")

        signed_in = self.client.post(
            "/login",
            data={"email": form["email"], "password": form["password"]},
        )
        self.assertEqual(signed_in.status_code, 302)
        self.assertIn("/digital-twin", signed_in.headers["Location"])
        self.assertEqual(self.client.get("/digital-twin").status_code, 200)


if __name__ == "__main__":
    unittest.main()
