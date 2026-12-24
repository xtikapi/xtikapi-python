# XTikAPI Python SDK, MCP Server (`uvx xtikapi-mcp`) & LangChain Toolkit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

Official Python ecosystem for [XTikAPI](https://xtikapi.com) — one API key for **21 social media platforms** (**257 normalized endpoints**): Douyin, Xiaohongshu (RedNote), WeChat Official Accounts, WeChat Channels, WeChat Search, Kuaishou, Bilibili, Weibo, Zhihu, Toutiao, Xingtu, Pugongying, TikTok, YouTube, Instagram, X (Twitter), Reddit, Threads, Telegram, LinkedIn, and Lemon8.

- **Pay per call ($0.002–$0.10)** — No monthly subscription, credits never expire, errors never charged.
- **94.4% fewer tokens via MCP** — Measured across 180 live recordings (Douyin 97.5%, TikTok 97.1%).
- **$0.20 free trial credit** — Get an API key at [xtikapi.com/settings/apikeys](https://xtikapi.com/settings/apikeys) (no card required).

## Packages

| Package | Install | Purpose |
| :--- | :--- | :--- |
| [`xtikapi`](./packages/xtikapi) | `pip install xtikapi` | Sync & Async Python SDK with auto-pagination, `X-Max-Price`, and `Idempotency-Key` |
| [`xtikapi-mcp`](./packages/xtikapi-mcp) | `uvx xtikapi-mcp` | Zero-dependency Python stdio MCP bridge to `https://xtikapi.com/v1/mcp` |
| [`langchain-xtikapi`](./packages/langchain-xtikapi) | `pip install langchain-xtikapi` | LangChain / LangGraph tools (`XTikAPIToolkit`) for social media research agents |

## Quick Start (`pip install xtikapi`)

```python
import os
from xtikapi import XTikClient

client = XTikClient(api_key=os.environ["XTIKAPI_API_KEY"])

# Search Douyin videos ($0.02)
res = client.call(
    "douyin.videos.search",
    {"keyword": "AI工具"},
    max_price_usd=0.05,
    idempotency_key="douyin-ai-tools-001",
)
for item in res["data"]["items"]:
    print(item.get("id"), item.get("text"))

# Auto-paginate TikTok comments
for page in client.paginate("tiktok.comments.list", {"video_id": "7300000000000000000"}, max_pages=3):
    print(len(page["data"]["items"]))
```

### Async Usage

```python
import asyncio
from xtikapi import AsyncXTikClient

async def main():
    async with AsyncXTikClient(api_key="dk_your_key") as client:
        res = await client.call("reddit.posts.search", {"query": "mcp server"})
        print(res["data"]["items"])

asyncio.run(main())
```

## Quick Start (`uvx xtikapi-mcp`)

```json
{
  "mcpServers": {
    "xtikapi": {
      "command": "uvx",
      "args": ["xtikapi-mcp"],
      "env": {
        "XTIKAPI_API_KEY": "dk_your_key"
      }
    }
  }
}
```

## Quick Start (`langchain-xtikapi`)

```python
from langchain_xtikapi import XTikAPIToolkit

toolkit = XTikAPIToolkit(api_key="dk_your_key")
tools = toolkit.get_tools()  # [xtikapi_find, xtikapi_describe, xtikapi_call]
```

## License

MIT © [XTikAPI](https://xtikapi.com)

## Examples

Standalone scripts in [`examples/social-data`](examples/social-data): TikTok engagement rate, Xiaohongshu (RedNote) search to CSV, and a daily archive of Chinese trending lists (Weibo, Douyin, Xiaohongshu, Zhihu, Bilibili, Kuaishou, TikTok). Each needs only `requests` and reads `XTIKAPI_KEY`.

