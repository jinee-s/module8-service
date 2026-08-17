import os
import time

import psycopg2
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

app = FastAPI()

START_TIME = time.time()

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests"
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds"
)

ROOT_REQUEST_COUNT = Counter(
    "root_requests_total",
    "Total requests to the root endpoint"
)


def get_database_connection():
    return psycopg2.connect(
        os.environ["DATABASE_URL"],
        connect_timeout=2
    )


@app.middleware("http")
async def count_requests(request, call_next):
    REQUEST_COUNT.inc()

    start_time = time.time()

    response = await call_next(request)

    REQUEST_DURATION.observe(time.time() - start_time)

    return response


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

    except Exception:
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
    ROOT_REQUEST_COUNT.inc()

    return {
        "service": "module8-service",
        "status": "running"
    }
