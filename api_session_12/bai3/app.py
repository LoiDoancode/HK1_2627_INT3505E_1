import time
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)


@app.get("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@app.post("/orders")
def create_order():
    body = request.get_json(silent=True) or {}
    item = body.get("item", "default-item")
    return jsonify({"id": 42, "item": item, "status": "created"}), 201


@app.get("/orders/<int:order_id>")
def get_order(order_id: int):
    return jsonify({"id": order_id, "status": "processing"}), 200


@app.get("/simulate/slow")
def simulate_slow():
    delay = min(max(request.args.get("delay", 0.2, type=float) or 0.2, 0.0), 2.0)
    time.sleep(delay)
    return jsonify({"delayed_seconds": delay}), 200


@app.get("/simulate/error")
def simulate_error():
    return jsonify({"error": "simulated internal error"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
