import json
import logging
import os
import time
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

STUDENT_TAG = os.getenv("STUDENT_TAG", "QusaiOmran")

logger = logging.getLogger("esof401")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(message)s"))
logger.handlers = [handler]

def log_json(level: str, message: str, **extra):
    payload = {"level": level, "student": STUDENT_TAG, "message": message, **extra}
    getattr(logger, level.lower(), logger.info)(json.dumps(payload))

app = FastAPI(title="ESOF401 Notes API")
NOTES = {}
COUNTER = 0

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "path", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "Request duration", ["path"])

class NoteIn(BaseModel):
    title: str
    body: str

@app.middleware("http")
async def track_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        log_json("error", "Unhandled exception", path=request.url.path, error=str(exc))
        raise
    duration = time.perf_counter() - start
    path = request.url.path
    REQUEST_COUNT.labels(request.method, path, response.status_code).inc()
    REQUEST_LATENCY.labels(path).observe(duration)
    log_json("info", "Request completed", method=request.method, path=path, status=response.status_code, duration_ms=round(duration * 1000, 2))
    return response

@app.get("/health")
def health():
    return {"status": "ok", "student": STUDENT_TAG}

@app.get("/notes")
def list_notes():
    return {"items": list(NOTES.values())}

@app.post("/notes", status_code=201)
def create_note(note: NoteIn):
    global COUNTER
    COUNTER += 1
    item = {"id": COUNTER, "title": note.title, "body": note.body}
    NOTES[COUNTER] = item
    return item

@app.get("/notes/{note_id}")
def get_note(note_id: int):
    if note_id not in NOTES:
        log_json("warning", "Note not found", note_id=note_id)
        raise HTTPException(status_code=404, detail="Note not found")
    return NOTES[note_id]

@app.get("/slow")
def slow_endpoint(delay: float = 1.0):
    time.sleep(min(max(delay, 0.1), 5.0))
    return {"delayed_seconds": delay}

@app.get("/metrics")
def metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)
