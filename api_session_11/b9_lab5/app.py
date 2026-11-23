from flask import Flask, request, jsonify

USERS = {
    1: {
        "first_name": "Văn",
        "last_name": "Nguyễn",
        "email": "van.nguyen@example.com"
    },
    2: {
        "first_name": "Trang",
        "last_name": "Trần",
        "email": "trang.tran@example.com"
    }
}

app = Flask(__name__)
app.json.ensure_ascii = False


def resolve_version():
    query_ver = request.args.get("version") or request.args.get("v")
    if query_ver:
        return str(query_ver)

    accept = request.headers.get("Accept", "")
    if "application/vnd.acme.user.v2+json" in accept:
        return "2"
    if "application/vnd.acme.user.v1+json" in accept:
        return "1"

    return "1"


@app.route("/users/<int:uid>")
def get_user(uid: int):
    u = USERS.get(uid)
    if not u:
        return jsonify(error="not found"), 404

    version = resolve_version()
    if version == "2":
        resp = jsonify({
            "id": uid,
            "first_name": u["first_name"],
            "last_name": u["last_name"],
            "email": u["email"]
        })
        resp.headers["Content-Type"] = "application/vnd.acme.user.v2+json"
    else:
        resp = jsonify({
            "id": uid,
            "full_name": f"{u['first_name']} {u['last_name']}",
            "email": u["email"]
        })
        resp.headers["Content-Type"] = "application/vnd.acme.user.v1+json"

    resp.headers["Vary"] = "Accept"
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
