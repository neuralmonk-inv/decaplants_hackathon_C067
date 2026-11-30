"""API for the DecaOS pages, plus the MCP tools on /mcp.

POST /workflow/run executes the plant decision and rewrites the submission
files. It does not call the experiment API.
"""

import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from decaos.mcp_server import mcp, mcp_http
from decaos.story import build_pages


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="DecaOS DP-7", version="1", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_cache = {"stamp": None, "pages": None}
_run_lock = asyncio.Lock()


def pages():
    from decaos.paths import SUBMISSION

    stamp = 0
    path = SUBMISSION / "recommendation.json"
    if path.exists():
        stamp = path.stat().st_mtime
    if _cache["pages"] is None or _cache["stamp"] != stamp:
        _cache["pages"] = build_pages()
        _cache["stamp"] = stamp
    return _cache["pages"]


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/home")
def home():
    return pages()["home"]


@app.get("/story")
def story():
    return pages()["story"]


@app.get("/overview")
def overview():
    return pages()["overview"]


@app.get("/architecture")
def architecture():
    return pages()["architecture"]


@app.get("/insight")
def insight():
    return pages()["insight"]


@app.post("/workflow/run")
async def workflow_run():
    """Run the same five-step plant decision as python run.py. Does not spend budget."""
    if _run_lock.locked():
        raise HTTPException(status_code=409, detail="A workflow run is already in progress.")
    await _run_lock.acquire()

    async def events():
        try:
            from decaos.agent_flow import iter_agent
            from decaos.platform import current_decision

            async for item in iter_agent():
                if item.get("type") == "done":
                    view = current_decision() or {}
                    view["type"] = "done"
                    view["elapsed_ms"] = item["elapsed_ms"]
                    view["steps"] = item["result"]["steps"]
                    view["recipe"] = item["result"]["recipe"]
                    payload = view
                    _cache["pages"] = None
                else:
                    payload = item
                yield f"data: {json.dumps(payload)}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(exc)})}\n\n"
        finally:
            _run_lock.release()

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@app.get("/workflow/drawing", response_class=HTMLResponse)
def workflow_drawing():
    from decaos.flowdraw import all_flows_html

    return HTMLResponse(
        all_flows_html(),
        headers={"Cache-Control": "no-store"},
    )


@app.get("/agent")
def agent():
    from decaos.live import account

    payload = dict(pages()["agent"])
    payload["account"] = account()
    return payload


@app.get("/platform")
def platform():
    from decaos.platform import build_platform

    return build_platform()


class Question(BaseModel):
    question: str
    layer: str | None = None


app.mount("/mcp", mcp_http)


@app.post("/ask")
def ask(body: Question):
    from decaos.rag import ask as ask_file

    try:
        return ask_file(body.question, layer=body.layer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
