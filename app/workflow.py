import asyncio
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from app.tools import fetch_mcp
from app.analysis import retrieve, assess, summarize
from app.models import Approval


class State(TypedDict, total=False):
    supplier_id: str
    evidence: dict
    policies: list[dict]
    risk: dict
    narrative: dict
    approval: dict
    status: str


def build(checkpointer):
    def collect(s):
        return {"evidence": asyncio.run(fetch_mcp(s["supplier_id"]))}

    def analyze(s):
        policies = retrieve("screening overdue invoices")
        return {"policies": policies, "risk": assess(s["evidence"]), "narrative": summarize(s["evidence"], policies), "status": "pending"}

    def approve(s):
        # Interrupt nodes replay on resume. Keep pre-interrupt work free of side effects.
        decision = Approval.model_validate(interrupt({"risk": s["risk"], "narrative": s["narrative"]})).model_dump()
        permitted = s["risk"]["tier"] in {"low", "high"}
        return {"approval": decision, "status": "approved" if decision["decision"] == "approve" and permitted else "rejected"}

    graph = StateGraph(State)
    for name, node in [("collect", collect), ("analyze", analyze), ("approve", approve)]:
        graph.add_node(name, node)
    graph.add_edge(START, "collect")
    graph.add_edge("collect", "analyze")
    graph.add_edge("analyze", "approve")
    graph.add_edge("approve", END)
    return graph.compile(checkpointer=checkpointer)
