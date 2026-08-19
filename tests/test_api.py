from fastapi.testclient import TestClient
from openapi_gen.api.server import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "groq_configured" in data


def test_generate_code_rejects_empty():
    response = client.post("/api/v1/generate/code", json={"source_code": "x"})
    assert response.status_code == 422