#!/usr/bin/env python3
"""Lab 9 self-check: looks at your Docker and CI files and tells you what is missing.
It does not need Docker installed.     Run:  python scripts/check_lab9.py
"""

import re
import sys
from pathlib import Path

import yaml

root = Path(__file__).resolve().parents[1]
ok_count = fail_count = 0


def check(label, passed, hint=""):
    global ok_count, fail_count
    print(f"{'[ OK ]' if passed else '[FAIL]'} {label}")
    if passed:
        ok_count += 1
    else:
        fail_count += 1
        if hint:
            print(f"        -> {hint}")


def read(name, code_only=False):
    p = root / name
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    if code_only:  # ignore comment lines, so TODO hints do not count as answers
        text = "\n".join(line for line in text.splitlines() if not line.strip().startswith("#"))
    return text


df = read("Dockerfile", code_only=True)
check("Dockerfile exists", bool(df), "create Dockerfile (Part C)")
check(
    "starts FROM a slim Python image", bool(re.search(r"^FROM python:3\.\d+-slim", df, re.M)), "FROM python:3.12-slim"
)
req_pos, src_pos = df.find("COPY requirements.txt"), df.find("COPY src/")
check(
    "copies requirements.txt BEFORE the code (layer cache)",
    0 <= req_pos < src_pos,
    "move COPY requirements.txt + RUN pip install above COPY src/",
)
check("installs dependencies without cache", "pip install --no-cache-dir -r requirements.txt" in df)
check("does not run as root", "USER " in df, "add a user: RUN useradd ... and USER appuser")
check(
    "server listens on 0.0.0.0:8000",
    "0.0.0.0" in df and "8000" in df,
    'CMD [..., "--host", "0.0.0.0", "--port", "8000"]',
)
check(
    "no secret in the Dockerfile",
    not re.search(r"(API_KEY|SECRET|PASSWORD)\s*=\s*\S+", df),
    "secrets go in .env, never in the image",
)

di = read(".dockerignore")
for item in (".env", ".venv", "*.db"):
    check(f".dockerignore excludes {item}", item in di)

try:
    comp = yaml.safe_load(read("compose.yaml")) or {}
except yaml.YAMLError as exc:
    comp = {}
    check("compose.yaml is valid YAML", False, str(exc))
svc = comp.get("services", {})
check("compose has an 'api' service", "api" in svc)
check("compose has a 'ui' service", "ui" in svc)
ui_env = str(svc.get("ui", {}).get("environment", ""))
check(
    "ui talks to http://api:8000",
    "http://api:8000" in ui_env,
    "ASSISTANT_API_URL: http://api:8000 (service name, not localhost!)",
)
check("api reads secrets from .env", svc.get("api", {}).get("env_file") in (".env", [".env"]))
check("database on a named volume", bool(comp.get("volumes")), "volumes: assistant-data:/data")

try:
    ci = yaml.safe_load(read(".github/workflows/ci.yml")) or {}
except yaml.YAMLError as exc:
    ci = {}
    check("ci.yml is valid YAML", False, str(exc))
ci_text = read(".github/workflows/ci.yml", code_only=True)
check("CI runs on pull requests", "pull_request" in ci_text)
check("CI runs ruff", "ruff check" in ci_text)
check("CI runs pytest", bool(re.search(r"run:\s*pytest", ci_text)))
check("CI builds the Docker image", "docker build" in ci_text)

print(f"\n{ok_count} OK, {fail_count} to fix")
sys.exit(1 if fail_count else 0)
