import json
import urllib.request

BASE_URL = "https://api.github.com"


def fetch(path: str):
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={"User-Agent": "api-design-patterns-homework"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, dict(resp.headers), json.loads(resp.read().decode("utf-8"))


if __name__ == "__main__":
    status, headers, repo = fetch("/repos/octocat/Hello-World")
    print(f"GET /repos/octocat/Hello-World -> {status}")
    print(f"X-RateLimit-Remaining: {headers.get('X-RateLimit-Remaining')}")
    print(f"Embedded owner keys: {list(repo.get('owner', {}).keys())[:5]}")

    status, headers, issues = fetch("/repos/octocat/Hello-World/issues?state=open&per_page=2")
    print(f"GET /issues?state=open&per_page=2 -> {status}, count={len(issues)}")
    print(f"Link header: {headers.get('Link', 'N/A')}")
