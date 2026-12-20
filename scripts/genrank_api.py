"""GenRank.com API v2 client with on-disk response cache and rate-limit guard.

- Reads the key only from the GENRANK_API_KEY environment variable.
- The key is never written to disk, logged, or included in error messages.
- Caches every response under CACHE_DIR, keyed by the request URL, and sends
  If-None-Match on revalidation so a cached edition can answer 304.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

API_BASE = "https://www.genrank.com/api/v2"
USER_AGENT = "PickByGenRank/1.0 (+https://github.com/g898598-cyber)"


class GenRankError(RuntimeError):
    """Raised when the API answers with an error this client cannot recover from."""


class BudgetExceeded(Exception):
    """Raised when this run reached its --max-fetch allowance of live calls."""


@dataclass
class ApiResult:
    data: dict
    fetched_at: str
    not_modified: bool  # True when the on-disk copy answered a 304


class GenRankClient:
    def __init__(self, key: str, cache_dir: Path, language: str = "ko", refresh: bool = False,
                 budget: int | None = None, offline: bool = False):
        if not key and not offline:
            raise GenRankError("GENRANK_API_KEY 환경변수가 비어 있습니다.")
        self.budget = budget
        self.offline = offline
        self._key = key
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.language = language
        self.refresh = refresh
        self.requests_made = 0
        self.cache_hits = 0
        self._remaining: int | None = None
        self._reset: float | None = None

    # ---- internals -----------------------------------------------------
    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / (hashlib.sha256(url.encode("utf-8")).hexdigest()[:24] + ".json")

    def _read_cache(self, url: str) -> dict | None:
        p = self._cache_path(url)
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def _write_cache(self, url: str, entry: dict) -> None:
        p = self._cache_path(url)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)

    def _wait_for_quota(self) -> None:
        """Pause when the sliding-window quota is about to run out."""
        if self._remaining is not None and self._remaining <= 1 and self._reset is not None:
            wait = self._reset - time.time() + 1.0
            if wait > 0:
                print(f"  … 한도 대기 {wait:.0f}s", file=sys.stderr, flush=True)
                time.sleep(min(wait, 70))
            self._remaining = None

    def _request(self, url: str, etag: str | None) -> tuple[int, dict, bytes]:
        headers = {
            "Authorization": f"Bearer {self._key}",
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        }
        if etag:
            headers["If-None-Match"] = etag
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                body = resp.read()
                return resp.status, dict(resp.headers.items()), body
        except urllib.error.HTTPError as e:
            body = e.read() if hasattr(e, "read") else b""
            return e.code, dict(e.headers.items()) if e.headers else {}, body
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise GenRankError(f"네트워크 오류: {type(e).__name__}") from None

    # ---- public --------------------------------------------------------
    def get(self, path: str, **params) -> ApiResult:
        params = {k: v for k, v in params.items() if v is not None}
        params.setdefault("language", self.language)
        url = f"{API_BASE}{path}?{urllib.parse.urlencode(sorted(params.items()))}"
        cached = self._read_cache(url)

        if cached and not self.refresh:
            self.cache_hits += 1
            return ApiResult(cached["data"], cached["fetched_at"], not_modified=False)

        if self.offline:
            raise GenRankError(f"오프라인 모드인데 캐시에 없습니다: {path}")
        if self.budget is not None and self.requests_made >= self.budget:
            raise BudgetExceeded(f"이번 실행 예산 {self.budget}회에 도달했습니다.")

        attempts = 0
        while True:
            attempts += 1
            self._wait_for_quota()
            self.requests_made += 1
            status, headers, body = self._request(url, cached.get("etag") if cached else None)
            lower = {k.lower(): v for k, v in headers.items()}
            if "x-ratelimit-remaining" in lower:
                try:
                    self._remaining = int(lower["x-ratelimit-remaining"])
                    self._reset = float(lower.get("x-ratelimit-reset", time.time() + 60))
                except ValueError:
                    pass

            if status == 304 and cached:
                self._write_cache(url, {**cached, "fetched_at": _now_iso()})
                return ApiResult(cached["data"], cached["fetched_at"], not_modified=True)
            if status == 200:
                data = json.loads(body.decode("utf-8"))
                entry = {
                    "url": url,
                    "fetched_at": _now_iso(),
                    "etag": lower.get("etag"),
                    "data": data,
                }
                self._write_cache(url, entry)
                return ApiResult(data, entry["fetched_at"], not_modified=False)
            if status == 429:
                wait = _float(lower.get("retry-after"), 20.0)
                if self._reset:
                    wait = max(wait, min(self._reset - time.time() + 1.0, 70))
                print(f"  429 한도 초과 — {wait:.0f}s 뒤 다시 시도", file=sys.stderr, flush=True)
                time.sleep(max(wait, 2))
                self._remaining = None
                if attempts > 4:
                    raise GenRankError("요청 한도(429)가 계속되어 멈췄습니다.")
                continue
            if status in (500, 502, 503, 504) and attempts <= 3:
                time.sleep(2 * attempts)
                continue
            if status == 401:
                raise GenRankError("인증 실패(401): GENRANK_API_KEY 값이 올바르지 않습니다.")
            if status == 404:
                raise GenRankError(f"찾을 수 없음(404): {path}")
            if status == 400:
                detail = body.decode("utf-8", "replace")[:200]
                raise GenRankError(f"잘못된 요청(400): {detail}")
            raise GenRankError(f"API 오류 {status}: {path}")


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _float(v, default: float) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def client_from_env(cache_dir: Path, refresh: bool = False) -> GenRankClient:
    key = os.environ.get("GENRANK_API_KEY", "")
    return GenRankClient(key, cache_dir, language="ko", refresh=refresh)
