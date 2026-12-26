"""GenRank.com API v2를 읽고 cache/에 저장한다. 키는 .env나 환경 변수에서만 읽는다."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.genrank.com/api/v2"
SECONDS_BETWEEN_CALLS = 6.5  # 분당 10건 한도


def api_key():
    key = os.environ.get("GENRANK_API_KEY", "")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("GENRANK_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("\"'")
    if not key:
        raise SystemExit("GENRANK_API_KEY가 비어 있습니다. .env에 키를 넣어 주세요.")
    return key


def get(path, **params):
    url = f"{BASE}{path}?{urllib.parse.urlencode({'language': 'ko', **params})}"
    file = ROOT / "cache" / f"{hashlib.sha1(url.encode()).hexdigest()[:16]}.json"
    if file.exists():
        return json.loads(file.read_text())
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key()}", "User-Agent": "slope-lab/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode()
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"GenRank API {error.code} {path}: {error.read().decode()[:300]}") from error
    file.parent.mkdir(exist_ok=True)
    file.write_text(body)
    time.sleep(SECONDS_BETWEEN_CALLS)
    return json.loads(body)
