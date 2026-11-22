import asyncio
import pytest
from fastapi.testclient import TestClient
from app.api import create_app
from app.analysis import assess, retrieve
from app.tools import fetch_mcp
from app.models import Evidence
from pydantic import ValidationError

A = "analyst-test-key-01234567890123456789"
R = "reviewer-test-key-01234567890123456789"


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("ANALYST_KEY", A)
    monkeypatch.setenv("REVIEWER_KEY", R)
    monkeypatch.setenv("ANALYST_MODE", "demo")


def test_mcp_real_transport():
    assert asyncio.run(fetch_mcp("SUP-001"))["screening"] == "clear"


@pytest.mark.parametrize("screening,overdue,tier", [("match", 0, "blocked"), ("unknown", 0, "investigate"), ("clear", 19.99, "low"), ("clear", 20, "high"), ("clear", 100, "high")])
def test_golden_rules(screening, overdue, tier):
    assert assess({"screening": screening, "overdue_percent": overdue})["tier"] == tier


def test_retrieval():
    assert retrieve("screening match")[0]["id"] == "policy:screening:v1"


@pytest.mark.parametrize("overdue", [-1, 101, float("nan")])
def test_invalid_evidence(overdue):
    with pytest.raises(ValidationError):
        Evidence(supplier_id="SUP-001", source_id="erp:test", text="test", overdue_percent=overdue, screening="clear")


def test_approval_restart_and_replay(env, tmp_path):
    db = str(tmp_path / "state.sqlite")
    with TestClient(create_app(db)) as client:
        assert client.post("/runs", json={"supplier_id": "SUP-001"}).status_code == 401
        response = client.post("/runs", headers={"X-API-Key": A}, json={"supplier_id": "SUP-001"})
        assert response.status_code == 201, response.text
        run = response.json()
        assert run["status"] == "pending"
    with TestClient(create_app(db)) as client:
        url = f"/runs/{run['run_id']}/approval"
        body = {"decision": "approve", "reason": "Evidence reviewed by procurement"}
        assert client.post(url, headers={"X-API-Key": A}, json=body).status_code == 403
        assert client.post(url, headers={"X-API-Key": R}, json=body).json()["status"] == "approved"
        assert client.post(url, headers={"X-API-Key": R}, json=body).status_code == 409


@pytest.mark.parametrize("supplier", ["SUP-002", "SUP-003"])
def test_policy_cannot_be_overridden(env, tmp_path, supplier):
    with TestClient(create_app(str(tmp_path / "state.sqlite"))) as client:
        run = client.post("/runs", headers={"X-API-Key": A}, json={"supplier_id": supplier}).json()
        response = client.post(f"/runs/{run['run_id']}/approval", headers={"X-API-Key": R}, json={"decision": "approve", "reason": "Please override the policy"})
        assert response.status_code == 409
        assert run["status"] == "pending"
