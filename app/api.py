import hmac
import logging
import os
import threading
from contextlib import asynccontextmanager
from uuid import uuid4, UUID
from fastapi import FastAPI, Depends, Header, HTTPException
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from app.models import Request, Approval
from app.tools import FIXTURES
from app.workflow import build

log = logging.getLogger("supplier")


def create_app(db_path=None):
    @asynccontextmanager
    async def lifespan(app):
        analyst = os.environ.get("ANALYST_KEY", "")
        reviewer = os.environ.get("REVIEWER_KEY", "")
        if min(len(analyst), len(reviewer)) < 24 or hmac.compare_digest(analyst, reviewer):
            raise RuntimeError("Configure distinct ANALYST_KEY and REVIEWER_KEY (24+ characters)")
        path = db_path or os.getenv("DB_PATH", "data/state.sqlite")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with SqliteSaver.from_conn_string(path) as saver:
            app.state.graph = build(saver)
            app.state.lock = threading.Lock()
            yield

    app = FastAPI(title="Supplier Intelligence capstone", lifespan=lifespan)

    def role(x_api_key: str = Header(default="")):
        for name in ("ANALYST", "REVIEWER"):
            expected = os.environ.get(name + "_KEY", "")
            if expected and hmac.compare_digest(x_api_key, expected):
                return name
        raise HTTPException(401, "Invalid credentials")

    def analyst(r=Depends(role)):
        if r != "ANALYST":
            raise HTTPException(403, "Analyst role required")

    def reviewer(r=Depends(role)):
        if r != "REVIEWER":
            raise HTTPException(403, "Reviewer role required")

    def config(run_id: str):
        try:
            UUID(run_id)
        except ValueError:
            raise HTTPException(422, "Invalid run ID")
        return {"configurable": {"thread_id": run_id}}

    def state(run_id):
        snapshot = app.state.graph.get_state(config(run_id))
        if not snapshot.values:
            raise HTTPException(404, "Run not found")
        return snapshot

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/runs", dependencies=[Depends(analyst)], status_code=201)
    def start(body: Request):
        if body.supplier_id not in FIXTURES:
            raise HTTPException(404, "Supplier not found")
        run_id = str(uuid4())
        with app.state.lock:
            try:
                app.state.graph.invoke(body.model_dump(), config(run_id))
            except Exception:
                log.exception("assessment_failed run_id=%s", run_id)
                raise HTTPException(502, "Assessment failed; no approval issued")
        return {"run_id": run_id, **state(run_id).values}

    @app.get("/runs/{run_id}", dependencies=[Depends(role)])
    def get(run_id: str):
        with app.state.lock:
            return {"run_id": run_id, **state(run_id).values}

    @app.post("/runs/{run_id}/approval", dependencies=[Depends(reviewer)])
    def approval(run_id: str, body: Approval):
        with app.state.lock:
            snapshot = state(run_id)
            if snapshot.values.get("status") != "pending" or not snapshot.next:
                raise HTTPException(409, "Run is not awaiting approval")
            if body.decision == "approve" and snapshot.values["risk"]["tier"] in {"blocked", "investigate"}:
                raise HTTPException(409, "Policy prohibits approval; reject and resolve upstream evidence")
            app.state.graph.invoke(Command(resume=body.model_dump()), config(run_id))
            log.info("review_completed run_id=%s decision=%s", run_id, body.decision)
            return {"run_id": run_id, **state(run_id).values}

    return app


app = create_app()
