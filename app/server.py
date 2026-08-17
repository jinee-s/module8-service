import os
import time

import psycopg2
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI()

START_TIME = time.time()

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests"
)


def get_database_connection():
    return psycopg2.connect(
        os.environ["DATABASE_URL"],
        connect_timeout=2
    )


@app.middleware("http")
async def count_requests(request, call_next):
    REQUEST_COUNT.inc()
    return await call_next(request)


@app.get("/live")
async def live():
    return {"ok": True}


@app.get("/ready")
async def ready():
    checks = {}
    ready_status = True

    try:
        conn = get_database_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()

        checks["database"] = "connected"

    except Exception as exc:
        checks["database"] = "disconnected"
        ready_status = False

    checks["uptime_seconds"] = int(time.time() - START_TIME)

    status_code = 200 if ready_status else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "ok": ready_status,
            "checks": checks
        }
    )


@app.get("/metrics")
async def metrics():
    return JSONResponse(
        content=generate_latest().decode(),
        media_type=CONTENT_TYPE_LATEST
    )


@app.get("/")
async def root():
    return {
        "service": "module8-service",
        "status": "running"
    }
