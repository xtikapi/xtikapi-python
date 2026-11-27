"""LangChain & LangGraph tools for XTikAPI (https://xtikapi.com)."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
from xtikapi import XTikClient


class _FindInput(BaseModel):
    query: str = Field(..., description='Natural-language search query, e.g. "douyin video comments" or "tiktok search"')
    platform: Optional[str] = Field(None, description="Optional platform filter, e.g. douyin, xiaohongshu, tiktok, wechat_mp, x, reddit")
    limit: int = Field(5, ge=1, le=10)


class _DescribeInput(BaseModel):
    endpoint_id: str = Field(..., description="Exact endpoint ID from xtikapi_find, e.g. douyin.videos.search")


class _CallInput(BaseModel):
    endpoint_id: str = Field(..., description="Exact endpoint ID, e.g. tiktok.videos.search")
    params: Dict[str, Any] = Field(default_factory=dict, description="Query or JSON body parameters")
    max_price_usd: Optional[float] = Field(None, description="Optional safety budget cap in USD")


class XTikFindTool(BaseTool):
    name: str = "xtikapi_find"
    description: str = "Search XTikAPI's 229 social media endpoints across 19 platforms (free)."
    args_schema: Type[BaseModel] = _FindInput
    client: XTikClient

    def _run(self, query: str, platform: Optional[str] = None, limit: int = 5) -> str:
        matches = self.client.search_catalog(query, platform=platform, limit=limit)
        summary = [
            {
                "id": m["id"],
                "method": m["method"],
                "price_usd": m["price"],
                "summary": m["summary"],
                "required_params": [p["name"] for p in m.get("params", []) if p.get("required")],
            }
            for m in matches
        ]
        return json.dumps({"results": summary}, ensure_ascii=False)


class XTikDescribeTool(BaseTool):
    name: str = "xtikapi_describe"
    description: str = "Get full parameters, HTTP method, and USD price for one XTikAPI endpoint ID (free)."
    args_schema: Type[BaseModel] = _DescribeInput
    client: XTikClient

    def _run(self, endpoint_id: str) -> str:
        return json.dumps(self.client.endpoint(endpoint_id), ensure_ascii=False)


class XTikCallTool(BaseTool):
    name: str = "xtikapi_call"
    description: str = "Execute an XTikAPI social media endpoint and return normalized JSON ($0.002-$0.04 per call; errors are free)."
    args_schema: Type[BaseModel] = _CallInput
    client: XTikClient

    def _run(
        self,
        endpoint_id: str,
        params: Optional[Dict[str, Any]] = None,
        max_price_usd: Optional[float] = None,
    ) -> str:
        res = self.client.call(endpoint_id, params or {}, max_price_usd=max_price_usd)
        return json.dumps(res, ensure_ascii=False)


class XTikAPIToolkit:
    """Provides find, describe, and call tools for LangChain / LangGraph agents."""

    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://xtikapi.com") -> None:
        self.client = XTikClient(api_key=api_key, base_url=base_url)

    def get_tools(self) -> List[BaseTool]:
        return [
            XTikFindTool(client=self.client),
            XTikDescribeTool(client=self.client),
            XTikCallTool(client=self.client),
        ]


__all__ = ["XTikAPIToolkit", "XTikFindTool", "XTikDescribeTool", "XTikCallTool"]
