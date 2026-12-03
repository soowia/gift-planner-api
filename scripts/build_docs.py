"""Экспортировать актуальную схему и собрать статическую Swagger UI."""
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

root = Path(__file__).absolute().parent.parent
site = root / "docs" / "site"
site.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, str(root / "manage.py"), "spectacular", "--file", str(root / "docs" / "openapi.yml"), "--validate", "--fail-on-warn"], check=True, cwd=root)
for name in ["index.html", "openapi.yml"]:
    shutil.copyfile(root / "docs" / name, site / name)
for name in ["swagger-ui.css", "swagger-ui-bundle.js"]:
    with urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.34.0/{name}", timeout=60) as response:
        (site / name).write_bytes(response.read())
print(f"Swagger UI собран: {site}")
