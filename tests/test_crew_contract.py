"""Actual CrewAI orchestration with a deterministic fake LLM; no provider claims."""
import pytest
from app.analysis import summarize, POLICIES
from app.tools import lookup


def test_real_crew_with_fake_llm(monkeypatch):
    crewai = pytest.importorskip("crewai")
    monkeypatch.setenv("CREWAI_TELEMETRY_DISABLED", "true")

    class FakeLLM(crewai.BaseLLM):
        def call(self, messages, **kwargs):
            return '{"summary":"Acme has 4 percent overdue invoices.","citations":["erp:SUP-001:v1"]}'

    output = summarize(lookup("SUP-001"), POLICIES, llm=FakeLLM(model="deterministic-test"))
    assert output["citations"] == ["erp:SUP-001:v1"]
