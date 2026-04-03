import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_policies():
    for country in ["usa", "eu", "china"]:
        response = client.get(f"/policies/{country}")
        assert response.status_code == 200
        assert "country" in response.json()
        assert response.json()["country"].lower() == country.lower()

# Note: Integration tests for /debate/start would require a running Ollama instance.
# These unit tests verify the endpoint structure.
def test_debate_endpoint_validation():
    # Test invalid rounds
    response = client.post("/debate/start", json={"topic": "Test", "rounds": 10})
    assert response.status_code == 422 # Validation error
    
    response = client.post("/debate/start", json={"topic": "Test", "rounds": 0})
    assert response.status_code == 422
