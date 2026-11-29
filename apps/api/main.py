"""Read-only API for the four DecaOS pages, plus the MCP tools on /mcp."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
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


@app.get("/overview")
def overview():
    return pages()["overview"]


@app.get("/architecture")
def architecture():
    return pages()["architecture"]


@app.get("/insight")
def insight():
    return pages()["insight"]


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
