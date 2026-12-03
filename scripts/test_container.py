"""Проверить отдельный тестовый Docker-контейнер и сохранность его volume.

Запуск: python scripts/test_container.py --image gift-planner-api:local
Создаёт и удаляет только собственные временные контейнеры и volume.
"""
import argparse
import json
import subprocess
import time
import urllib.error
import urllib.request
from uuid import uuid4

parser = argparse.ArgumentParser()
parser.add_argument("--image", default="gift-planner-api:local")
parser.add_argument("--port", type=int, default=18080)
args = parser.parse_args()
identifier = "gift-test-" + uuid4().hex[:12]
volume = identifier + "-data"
base = f"http://127.0.0.1:{args.port}"


def docker(*arguments):
    return subprocess.run(["docker", *arguments], check=True, text=True, capture_output=True).stdout.strip()


def request(path, method="GET", data=None):
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(base + path, data=body, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as response:
        raw = response.read()
        return None if not raw else json.loads(raw)


def start():
    docker("run", "--detach", "--name", identifier, "--publish", f"127.0.0.1:{args.port}:8000", "--volume", f"{volume}:/data", args.image)
    for _ in range(60):
        try:
            if request("/health/ready/")["status"] == "ready":
                return
        except (OSError, urllib.error.URLError):
            time.sleep(1)
    raise RuntimeError("Контейнер не прошёл проверку готовности")


try:
    docker("volume", "create", volume)
    start()
    gift = request("/api/v1/gifts/", "POST", {"name": "Тестовый подарок", "recipient": "Мама", "occasion": "Новый год", "price_kopecks": 150050, "status": "planned"})
    assert request("/api/v1/summary/")["remaining_kopecks"] == 150050
    request(f"/api/v1/gifts/{gift['id']}/", "PATCH", {"status": "bought"})
    assert request("/api/v1/summary/")["remaining_kopecks"] == 0
    docker("rm", "--force", identifier)
    start()
    restored = request(f"/api/v1/gifts/{gift['id']}/")
    assert restored["status"] == "bought" and restored["price_kopecks"] == 150050
    request(f"/api/v1/gifts/{gift['id']}/", "DELETE")
    assert request("/api/v1/summary/")["count"] == 0
    print("Docker: API, бюджет, смена статуса, пересоздание контейнера, сохранение volume и удаление — OK")
except Exception:
    subprocess.run(["docker", "logs", identifier], check=False)
    raise
finally:
    subprocess.run(["docker", "rm", "--force", identifier], check=False, capture_output=True)
    subprocess.run(["docker", "volume", "rm", volume], check=False, capture_output=True)
