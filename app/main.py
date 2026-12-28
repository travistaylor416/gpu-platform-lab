"""Ticket classifier API with health checks and Prometheus metrics."""
import logging
import os
import random
import signal
import sys
import time

from flask import Flask, Response, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from model import ModelLoadError, load_model

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("model-api")

MAX_TEXT = 5000

REQUESTS = Counter("model_api_requests_total", "Prediction requests", ["status"])
LATENCY = Histogram(
    "model_api_request_duration_seconds",
    "Prediction request time",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
PREDICTIONS = Counter("model_api_predictions_total", "Predictions by label", ["label"])
MODEL_INFO = Gauge("model_api_model_info", "Loaded model version", ["version"])


def create_app(model_path="", error_rate=0.0, latency_ms=0):
    """error_rate and latency_ms inject faults for the incident drills."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    model = load_model(model_path)
    MODEL_INFO.labels(version=model.version).set(1)

    def classify():
        body = request.get_json(silent=True)
        text = body.get("text") if isinstance(body, dict) else None
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
            return {"error": f"send JSON with 'text', 1 to {MAX_TEXT} characters"}, 400
        if latency_ms:
            time.sleep(latency_ms / 1000)
        if random.random() < error_rate:
            log.error("injected failure (ERROR_RATE=%s)", error_rate)
            return {"error": "injected failure"}, 500
        result = model.predict(text)
        PREDICTIONS.labels(label=result["label"]).inc()
        return {**result, "model": model.version}, 200

    @app.post("/predict")
    def predict():
        start = time.perf_counter()
        status = 500
        try:
            payload, status = classify()
            return jsonify(payload), status
        finally:
            LATENCY.observe(time.perf_counter() - start)
            REQUESTS.labels(status=str(status)).inc()

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.get("/readyz")
    def readyz():
        return jsonify(status="ready", model=model.version)

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

    return app


def main():
    from waitress import serve

    # Python runs as PID 1 in the container, where SIGTERM is ignored unless handled.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        app = create_app(
            model_path=os.getenv("MODEL_PATH", ""),
            error_rate=float(os.getenv("ERROR_RATE", "0")),
            latency_ms=int(os.getenv("LATENCY_MS", "0")),
        )
    except (ModelLoadError, ValueError) as exc:
        log.critical("startup failed: %s", exc)
        sys.exit(1)
    # One process, many threads: every request updates the same metrics.
    serve(app, host="0.0.0.0", port=8080, threads=8)


if __name__ == "__main__":
    main()
