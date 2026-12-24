# langchain-xtikapi — LangChain & LangGraph Tools for XTikAPI

Official LangChain / LangGraph integration for **[XTikAPI](https://xtikapi.com)**: let Python AI agents discover and call **257 normalized social media endpoints** across **21 platforms** with built-in per-call USD budget caps.

- **21 platforms under one API key**: Douyin (抖音), Xiaohongshu / RedNote (小红书), WeChat Official Accounts (公众号), WeChat Channels (视频号), WeChat Search (微信搜一搜), Kuaishou (快手), Bilibili (B站), Weibo (微博), Zhihu (知乎), Toutiao (今日头条), Xingtu (巨量星图), Pugongying (蒲公英), TikTok, YouTube, Instagram, X (Twitter), Reddit, Threads, Telegram, LinkedIn, and Lemon8.
- **3 compact tools via `XTikAPIToolkit`** (keeps tool-definition tokens low instead of binding 257 separate tools):
  - `xtikapi_find` (**free**) — search the catalog by keyword and optional `platform`;
  - `xtikapi_describe` (**free**) — inspect full parameter schema, HTTP method, and exact USD price for an `endpoint_id`;
  - `xtikapi_call` (**`$0.002`–`$0.10` per call**) — execute an endpoint with an optional `max_price_usd` safety cap; failed calls are **not charged**.
- **91.4% fewer tokens than raw platform JSON**: Normalized `{ data, meta }` outputs prevent multi-megabyte social API payloads from blowing up LangGraph state.
- **`$0.20` free trial**: Verify your email at [xtikapi.com](https://xtikapi.com/settings/apikeys) for `$0.20` in trial balance (up to 100 calls at `$0.002`, no card required). Prepaid balance never expires.

---

## Install

Requires Python 3.9+ (`langchain-core>=0.3.0`, `pydantic>=2.0.0`, `xtikapi>=0.1.0`).

```bash
pip install langchain-xtikapi
export XTIKAPI_API_KEY="dk_your_api_key_here"
```

Keep your key in `XTIKAPI_API_KEY`—never hardcode real API keys in source files.

---

## Use with a LangGraph / LangChain Agent

```python
from langchain_xtikapi import XTikAPIToolkit

toolkit = XTikAPIToolkit()  # Reads XTIKAPI_API_KEY from environment
tools = toolkit.get_tools()  # [XTikFindTool, XTikDescribeTool, XTikCallTool]

# Bind to any tool-calling chat model or LangGraph agent:
# llm_with_tools = chat_model.bind_tools(tools)
# agent = create_react_agent(chat_model, tools)
```

---

## Runnable Examples (5 Core Platforms & Per-Call Prices)

You can invoke `XTikCallTool` (and `XTikFindTool` / `XTikDescribeTool`) directly in Python or through an agent tool call. Passing `max_price_usd` caps the maximum spend of that call at the gateway level:

```python
import json
from langchain_xtikapi import XTikAPIToolkit

toolkit = XTikAPIToolkit()
find_tool, describe_tool, call_tool = toolkit.get_tools()

# Free catalog lookup ($0.00)
print(find_tool.invoke({"query": "trending hot list", "platform": "weibo"}))

# 1. Search Douyin videos (`douyin.videos.search` — $0.02 / call)
douyin_raw = call_tool.invoke({
    "endpoint_id": "douyin.videos.search",
    "params": {"keyword": "露营装备"},
    "max_price_usd": 0.02,
})
print("Douyin videos:", len(json.loads(douyin_raw)["data"]["items"]))

# 2. Search Xiaohongshu / RedNote notes (`xiaohongshu.notes.search` — $0.02 / call)
xhs_raw = call_tool.invoke({
    "endpoint_id": "xiaohongshu.notes.search",
    "params": {"keyword": "咖啡机测评", "time_filter": "一周内"},
    "max_price_usd": 0.02,
})
print("Xiaohongshu notes:", len(json.loads(xhs_raw)["data"]["items"]))

# 3. Look up a TikTok account (`tiktok.accounts.detail` — $0.002 / call)
tiktok_raw = call_tool.invoke({
    "endpoint_id": "tiktok.accounts.detail",
    "params": {"uniqueId": "nasa"},
    "max_price_usd": 0.002,
})
print("TikTok followers:", json.loads(tiktok_raw)["data"].get("followers"))

# 4. Read X (Twitter) posts from an account (`x.posts.list` — $0.002 / call)
x_raw = call_tool.invoke({
    "endpoint_id": "x.posts.list",
    "params": {"screen_name": "OpenAI"},
    "max_price_usd": 0.002,
})
print("X posts:", len(json.loads(x_raw)["data"]["items"]))

# 5. Fetch Weibo Hot Search trending list (`weibo.trends.hot` — $0.002 / call)
weibo_raw = call_tool.invoke({
    "endpoint_id": "weibo.trends.hot",
    "params": {},
    "max_price_usd": 0.002,
})
print("Weibo #0/#1:", json.loads(weibo_raw)["data"]["items"][:2])
```

| Platform & Task | `endpoint_id` | Required `params` | Price / Call |
| :--- | :--- | :--- | :--- |
| **Douyin video search** | `douyin.videos.search` | `{"keyword": "..."}` | **`$0.02`** |
| **Xiaohongshu note search** | `xiaohongshu.notes.search` | `{"keyword": "..."}` | **`$0.02`** |
| **TikTok account lookup** | `tiktok.accounts.detail` | `{"uniqueId": "..."}` | **`$0.002`** |
| **X (Twitter) user posts** | `x.posts.list` | `{"screen_name": "..."}` | **`$0.002`** |
| **Weibo Hot Search** | `weibo.trends.hot` | `{}` | **`$0.002`** |

---

## 中文说明

`langchain-xtikapi` 是 **[XTikAPI](https://xtikapi.com/zh)** 的官方 LangChain / LangGraph 工具包，方便在 Python Agent 工作流中按需检索并调用 **21 个国内外社交平台的 257 个公开数据接口**。

### 工具设计与计费说明

- **3 个精简工具（不占满模型上下文）**：
  - `xtikapi_find`（**免费**）：按关键词和平台名检索匹配的接口 ID 与价格；
  - `xtikapi_describe`（**免费**）：查看单个接口的完整参数说明与单价；
  - `xtikapi_call`（**每次 `$0.002`–`$0.10`**）：执行接口调用并返回归一化 `{ data, meta }` JSON，支持通过 `max_price_usd` 锁死单次调用预算上限，超时或报错**不扣费**。
- **覆盖 21 个平台**：抖音、小红书、微信公众号、视频号、微信搜一搜、快手、B 站、微博、知乎、今日头条、巨量星图、蒲公英、TikTok、YouTube、Instagram、X（Twitter）、Reddit、Threads、Telegram、LinkedIn、Lemon8。
- **无月费 + `$0.20` 免费试用**：注册验证邮箱即送 **`$0.20` 试用额度**（无需绑卡），后续按量充值 `$10` 起，余额永不过期。完整价格表见 [xtikapi.com/zh/pricing](https://xtikapi.com/zh/pricing)。

### 安装与 5 个常用平台示例

```bash
pip install langchain-xtikapi
export XTIKAPI_API_KEY="dk_你的密钥"
```

```python
from langchain_xtikapi import XTikAPIToolkit

_, _, call_tool = XTikAPIToolkit().get_tools()

# 1) 抖音搜视频（$0.02/次）
call_tool.invoke({"endpoint_id": "douyin.videos.search", "params": {"keyword": "露营装备"}, "max_price_usd": 0.02})

# 2) 小红书搜笔记（$0.02/次）
call_tool.invoke({"endpoint_id": "xiaohongshu.notes.search", "params": {"keyword": "咖啡机测评"}, "max_price_usd": 0.02})

# 3) TikTok 查账号（$0.002/次）
call_tool.invoke({"endpoint_id": "tiktok.accounts.detail", "params": {"uniqueId": "nasa"}, "max_price_usd": 0.002})

# 4) X（推特）读帖子（$0.002/次）
call_tool.invoke({"endpoint_id": "x.posts.list", "params": {"screen_name": "OpenAI"}, "max_price_usd": 0.002})

# 5) 微博实时热搜（$0.002/次）
call_tool.invoke({"endpoint_id": "weibo.trends.hot", "params": {}, "max_price_usd": 0.002})
```

---

## Links

- **Base Python SDK**: [`pip install xtikapi`](https://pypi.org/project/xtikapi/)
- **MCP Server**: [`uvx xtikapi-mcp`](https://pypi.org/project/xtikapi-mcp/) · [Hosted MCP (`https://xtikapi.com/v1/mcp`)](https://xtikapi.com/mcp)
- **API Catalog & Pricing**: [xtikapi.com/apis](https://xtikapi.com/apis) · [xtikapi.com/pricing](https://xtikapi.com/pricing) · [`/llms.txt`](https://xtikapi.com/llms.txt)
