from __future__ import annotations

import os
import re
from typing import Any, AsyncIterator, Dict, Iterator, List, Optional
from urllib.parse import quote

import httpx

DEFAULT_BASE_URL = "https://xtikapi.com"


class XTikError(Exception):
    """Structured error returned by the XTikAPI gateway."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        status: int,
        charged: bool = False,
        retry: bool = False,
        request_id: Optional[str] = None,
        retry_after_seconds: Optional[int] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.charged = charged
        self.retry = retry
        self.request_id = request_id
        self.retry_after_seconds = retry_after_seconds

    def __repr__(self) -> str:
        return f"XTikError(code={self.code!r}, status={self.status}, charged={self.charged}, message={str(self)!r})"


def _clean_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not params:
        return {}
    return {k: v for k, v in params.items() if v is not None and v != ""}


def _parse_error(response: httpx.Response) -> XTikError:
    try:
        payload = response.json()
    except Exception:
        payload = {}
    err = payload.get("error") if isinstance(payload, dict) else {}
    meta = payload.get("meta") if isinstance(payload, dict) else {}
    if not isinstance(err, dict):
        err = {}
    if not isinstance(meta, dict):
        meta = {}
    return XTikError(
        err.get("message") or response.text or f"Request failed with HTTP {response.status_code}",
        code=err.get("code") or f"http_{response.status_code}",
        status=response.status_code,
        charged=bool(err.get("charged", False)),
        retry=bool(err.get("retry", response.status_code >= 500)),
        request_id=meta.get("request_id"),
        retry_after_seconds=err.get("retry_after_seconds"),
    )


def _score_endpoints(endpoints: List[Dict[str, Any]], query: str, platform: Optional[str], limit: int) -> List[Dict[str, Any]]:
    terms = [t for t in re.split(r"[^a-z0-9\u4e00-\u9fff]+", query.lower()) if t]
    filtered = [e for e in endpoints if not platform or e.get("platform") == platform]
    if not terms:
        return filtered[:limit]
    scored = []
    for ep in filtered:
        hay = " ".join(
            str(ep.get(k, "")) for k in ("id", "platform", "resource", "action", "summary", "description")
        ).lower()
        score = 0
        for t in terms:
            if ep.get("platform") == t:
                score += 6
            elif ep.get("resource") == t or ep.get("action") == t:
                score += 4
            elif t in hay:
                score += 2
        if score > 0:
            scored.append((score, ep))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [ep for _, ep in scored[:limit]]


class XTikClient:
    """Synchronous client for XTikAPI (https://xtikapi.com)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        client: Optional[httpx.Client] = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("XTIKAPI_API_KEY")
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={"Accept": "application/json", "User-Agent": "xtikapi-python/0.1.0"},
        )
        self._catalog_cache: Dict[str, Dict[str, Any]] = {}

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "XTikClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def status(self) -> Dict[str, Any]:
        """Free public gateway status check."""
        return self._request("GET", "/v1/status", auth=False)

    def catalog(self, *, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """Fetch all public endpoint specifications (free, cached in memory)."""
        if self._catalog_cache and not force_refresh:
            return list(self._catalog_cache.values())
        data = self._request("GET", "/v1/catalog", auth=False)
        endpoints = data.get("endpoints", [])
        self._catalog_cache = {ep["id"]: ep for ep in endpoints}
        return endpoints

    def endpoint(self, endpoint_id: str) -> Dict[str, Any]:
        """Fetch one endpoint specification by ID (free)."""
        if endpoint_id in self._catalog_cache:
            return self._catalog_cache[endpoint_id]
        spec = self._request("GET", f"/v1/catalog/{quote(endpoint_id, safe='')}", auth=False)
        self._catalog_cache[endpoint_id] = spec
        return spec

    def search_catalog(self, query: str, *, platform: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Search all endpoints locally by keyword and optional platform (free)."""
        return _score_endpoints(self.catalog(), query, platform, limit)

    def call(
        self,
        endpoint_id: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        max_price_usd: Optional[float] = None,
        idempotency_key: Optional[str] = None,
        method: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Call any XTikAPI endpoint by ID (e.g. `douyin.videos.search`)."""
        clean = _clean_params(params)
        if method is None:
            spec = self.endpoint(endpoint_id)
            http_method = spec["method"].upper()
            path = spec["path"]
        else:
            http_method = method.upper()
            parts = endpoint_id.split(".")
            if len(parts) != 3:
                raise XTikError(
                    f'Invalid endpoint id "{endpoint_id}". Expected "<platform>.<resource>.<action>".',
                    code="invalid_endpoint_id",
                    status=400,
                )
            path = f"/v1/{'/'.join(parts)}"

        headers: Dict[str, str] = {}
        if max_price_usd is not None:
            headers["X-Max-Price"] = str(max_price_usd)
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        if http_method == "GET":
            return self._request("GET", path, auth=True, params=clean, headers=headers)
        return self._request("POST", path, auth=True, json_body=clean, headers=headers)

    def paginate(
        self,
        endpoint_id: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        max_pages: int = 5,
        max_price_usd: Optional[float] = None,
        idempotency_key: Optional[str] = None,
    ) -> Iterator[Dict[str, Any]]:
        """Iterate pages automatically by merging `data.next` until exhausted."""
        current = dict(params or {})
        for page_index in range(max_pages):
            key = f"{idempotency_key}-p{page_index}" if idempotency_key else None
            res = self.call(
                endpoint_id,
                current,
                max_price_usd=max_price_usd,
                idempotency_key=key,
            )
            yield res
            next_cursor = (res.get("data") or {}).get("next")
            if not isinstance(next_cursor, dict) or not next_cursor:
                return
            current.update(next_cursor)

    def _request(
        self,
        method: str,
        path: str,
        *,
        auth: bool,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        req_headers = dict(headers or {})
        if auth:
            if not self.api_key:
                raise XTikError(
                    "XTIKAPI_API_KEY is required. Pass api_key=... or set XTIKAPI_API_KEY. "
                    "Get a key at https://xtikapi.com/settings/apikeys",
                    code="unauthorized",
                    status=401,
                )
            req_headers["Authorization"] = f"Bearer {self.api_key}"
        response = self._client.request(method, path, params=params, json=json_body, headers=req_headers)
        if response.status_code >= 400:
            raise _parse_error(response)
        return response.json()


class AsyncXTikClient:
    """Asynchronous client for XTikAPI (https://xtikapi.com)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("XTIKAPI_API_KEY")
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            headers={"Accept": "application/json", "User-Agent": "xtikapi-python/0.1.0"},
        )
        self._catalog_cache: Dict[str, Dict[str, Any]] = {}

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncXTikClient":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.aclose()

    async def status(self) -> Dict[str, Any]:
        return await self._request("GET", "/v1/status", auth=False)

    async def catalog(self, *, force_refresh: bool = False) -> List[Dict[str, Any]]:
        if self._catalog_cache and not force_refresh:
            return list(self._catalog_cache.values())
        data = await self._request("GET", "/v1/catalog", auth=False)
        endpoints = data.get("endpoints", [])
        self._catalog_cache = {ep["id"]: ep for ep in endpoints}
        return endpoints

    async def endpoint(self, endpoint_id: str) -> Dict[str, Any]:
        if endpoint_id in self._catalog_cache:
            return self._catalog_cache[endpoint_id]
        spec = await self._request("GET", f"/v1/catalog/{quote(endpoint_id, safe='')}", auth=False)
        self._catalog_cache[endpoint_id] = spec
        return spec

    async def search_catalog(self, query: str, *, platform: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        return _score_endpoints(await self.catalog(), query, platform, limit)

    async def call(
        self,
        endpoint_id: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        max_price_usd: Optional[float] = None,
        idempotency_key: Optional[str] = None,
        method: Optional[str] = None,
    ) -> Dict[str, Any]:
        clean = _clean_params(params)
        if method is None:
            spec = await self.endpoint(endpoint_id)
            http_method = spec["method"].upper()
            path = spec["path"]
        else:
            http_method = method.upper()
            parts = endpoint_id.split(".")
            if len(parts) != 3:
                raise XTikError(
                    f'Invalid endpoint id "{endpoint_id}". Expected "<platform>.<resource>.<action>".',
                    code="invalid_endpoint_id",
                    status=400,
                )
            path = f"/v1/{'/'.join(parts)}"

        headers: Dict[str, str] = {}
        if max_price_usd is not None:
            headers["X-Max-Price"] = str(max_price_usd)
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        if http_method == "GET":
            return await self._request("GET", path, auth=True, params=clean, headers=headers)
        return await self._request("POST", path, auth=True, json_body=clean, headers=headers)

    async def paginate(
        self,
        endpoint_id: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        max_pages: int = 5,
        max_price_usd: Optional[float] = None,
        idempotency_key: Optional[str] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        current = dict(params or {})
        for page_index in range(max_pages):
            key = f"{idempotency_key}-p{page_index}" if idempotency_key else None
            res = await self.call(
                endpoint_id,
                current,
                max_price_usd=max_price_usd,
                idempotency_key=key,
            )
            yield res
            next_cursor = (res.get("data") or {}).get("next")
            if not isinstance(next_cursor, dict) or not next_cursor:
                return
            current.update(next_cursor)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        auth: bool,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        req_headers = dict(headers or {})
        if auth:
            if not self.api_key:
                raise XTikError(
                    "XTIKAPI_API_KEY is required. Pass api_key=... or set XTIKAPI_API_KEY. "
                    "Get a key at https://xtikapi.com/settings/apikeys",
                    code="unauthorized",
                    status=401,
                )
            req_headers["Authorization"] = f"Bearer {self.api_key}"
        response = await self._client.request(method, path, params=params, json=json_body, headers=req_headers)
        if response.status_code >= 400:
            raise _parse_error(response)
        return response.json()
