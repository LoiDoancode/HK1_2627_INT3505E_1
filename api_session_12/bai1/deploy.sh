#!/usr/bin/env bash
set -euo pipefail

SHA="${1:?Usage: deploy.sh <git-sha>}"
IMAGE="ghcr.io/${GITHUB_REPO:?Set GITHUB_REPO}:${SHA}"
CONTAINER="flask-api"
PORT=8000

PREV_IMAGE="$(docker inspect -f '{{.Config.Image}}' "${CONTAINER}" 2>/dev/null || true)"

docker pull "${IMAGE}"
docker rm -f "${CONTAINER}" 2>/dev/null || true
docker run -d --name "${CONTAINER}" -p "${PORT}:8000" --restart unless-stopped "${IMAGE}"

for i in $(seq 1 10); do
  if curl -fsS "http://127.0.0.1:${PORT}/readyz" >/dev/null; then
    echo "Deploy succeeded: ${IMAGE}"
    exit 0
  fi
  sleep 2
done

echo "Readiness check failed, rolling back..." >&2
docker rm -f "${CONTAINER}" 2>/dev/null || true
if [ -n "${PREV_IMAGE}" ]; then
  docker run -d --name "${CONTAINER}" -p "${PORT}:8000" --restart unless-stopped "${PREV_IMAGE}"
fi
exit 1
