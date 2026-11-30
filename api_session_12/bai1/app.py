from flask import Flask, jsonify, request

app = Flask(__name__)

ITEMS = [
    {"id": 1, "name": "Service Mesh Guide"},
    {"id": 2, "name": "Observability Handbook"},
]


@app.get("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@app.get("/readyz")
def readyz():
    return jsonify({"status": "ready"}), 200


@app.get("/api/v1/items")
def list_items():
    return jsonify({"items": ITEMS}), 200


@app.post("/api/v1/items")
def create_item():
    body = request.get_json(silent=True) or {}
    name = body.get("name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64:
        return jsonify({"error": "invalid name"}), 400
    item = {"id": len(ITEMS) + 1, "name": name.strip()}
    ITEMS.append(item)
    return jsonify(item), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
