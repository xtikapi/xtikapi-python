# xtikapi — Python SDK for XTikAPI

Sync and async Python client for **[XTikAPI](https://xtikapi.com)**: read public posts, comments, profiles, creator metrics, and trending lists across **21 social media platforms** (**257 endpoints**) with a single API key and one normalized `{ data, meta }` JSON response shape.

- **Chinese + global platforms under one key**: Douyin (抖音), Xiaohongshu / RedNote (小红书), WeChat Official Accounts (公众号), WeChat Channels (视频号), WeChat Search (微信搜一搜), Kuaishou (快手), Bilibili (B站), Weibo (微博), Zhihu (知乎), Toutiao (今日头条), Xingtu (巨量星图), Pugongying (小红书蒲公英), TikTok, YouTube, Instagram, X (Twitter), Reddit, Threads, Telegram, LinkedIn, and Lemon8.
- **Pay per call from `$0.002`**: Fixed USD price per call (`$0.002`–`$0.10`), listed at [xtikapi.com/pricing](https://xtikapi.com/pricing). No monthly subscription; prepaid balance never expires.
- **Errors are free**: Timeouts, upstream HTTP errors, invalid parameters, and requests stopped by `max_price_usd` (`X-Max-Price`) are never billed.
- **`$0.20` free trial**: Verify your email at [xtikapi.com](https://xtikapi.com/settings/apikeys) for `$0.20` in trial balance (up to 100 calls at `$0.002`), no credit card required.
- **Built for scripts and AI agents**: Automatic cursor pagination (`client.paginate`), per-call spend caps (`max_price_usd`), 24-hour free retry deduplication (`idempotency_key`), and **91.4% fewer tokens** than raw platform JSON (94.4% fewer via MCP, measured across 180 live endpoint recordings).

---

## Install

Requires Python 3.9+ (`httpx` is the only runtime dependency).

```bash
pip install xtikapi
export XTIKAPI_API_KEY="dk_your_api_key_here"
```

Keep your key in `XTIKAPI_API_KEY`—never hardcode real API keys in source files.

---

## Platform Coverage & Starting Prices

Every endpoint and its exact per-call USD price can be browsed without a key at [xtikapi.com/apis](https://xtikapi.com/apis) or via `client.catalog()`.

| Platform | Endpoints | Price / Call (USD) | Common Endpoint IDs |
| :--- | ---: | :--- | :--- |
| **Douyin (抖音)** | 34 | `$0.002`–`$0.02` | `douyin.videos.search` (`$0.02`), `douyin.videos.detail` (`$0.002`), `douyin.comments.list` (`$0.002`), `douyin.trends.hot` (`$0.002`), `douyin.index_trends.list` (`$0.002`) |
| **Xiaohongshu / RedNote (小红书)** | 16 | `$0.02` | `xiaohongshu.notes.search`, `xiaohongshu.notes.detail`, `xiaohongshu.comments.list`, `xiaohongshu.notes.list`, `xiaohongshu.trends.hot` |
| **TikTok** | 24 | `$0.002` | `tiktok.accounts.detail`, `tiktok.videos.list`, `tiktok.videos.search`, `tiktok.comments.list`, `tiktok.trends.hot` |
| **X (Twitter)** | 22 | `$0.002` | `x.posts.list`, `x.posts.search`, `x.posts.detail`, `x.comments.list`, `x.accounts.detail` |
| **Weibo (微博)** | 12 | `$0.002` | `weibo.trends.hot`, `weibo.posts.search`, `weibo.posts.list`, `weibo.comments.list` |
| **Zhihu (知乎)** | 16 | `$0.002` | `zhihu.trends.hot`, `zhihu.question_answers.list`, `zhihu.posts.search` |
| **Bilibili (B站)** & **Kuaishou (快手)** | 10 / 9 | `$0.002`–`$0.02` | `bilibili.trends.hot` (`$0.002`), `bilibili.comments.list` (`$0.002`), `kuaishou.trends.hot` (`$0.002`), `kuaishou.videos.list` (`$0.02`) |
| **WeChat MP, Channels & Search (微信)** | 7 / 12 / 1 | `$0.02` | `wechat_mp.posts.list`, `wechat_channels.videos.search`, `wechat.posts.search` |
| **Xingtu (星图)** & **Pugongying (蒲公英)** | 14 / 15 | `$0.002`–`$0.04` | Creator discovery, audience profiles, and commercial rate cards |
| **YouTube, Instagram, Reddit, Threads, Telegram** | 12 / 9 / 11 / 5 / 5 | `$0.002`–`$0.004` | `youtube.videos.list` (`$0.002`), `instagram.posts.list` (`$0.002`), `reddit.posts.search` (`$0.002`), `threads.posts.list` (`$0.004`), `telegram.channel_posts.list` (`$0.002`) |
| **LinkedIn, Toutiao (头条), Lemon8** | 8 / 4 / 11 | `$0.002`–`$0.10` | `linkedin.accounts.detail`, `toutiao.posts.detail` (`$0.002`), `lemon8.trends.hot` (`$0.002`) |

---

## Runnable Examples (5 Core Platforms)

All examples below read `XTIKAPI_API_KEY` from the environment and set `max_price_usd` so no single request can exceed the expected catalog price.

### 1. Search Douyin videos (`douyin.videos.search` — `$0.02` / call)

```python
from xtikapi import XTikClient

with XTikClient() as client:
    res = client.call(
        "douyin.videos.search",
        {"keyword": "露营装备"},
        max_price_usd=0.02,
    )
    for video in res["data"]["items"][:5]:
        author = video.get("author") or {}
        print(video["id"], f"likes={video.get('likeCount', 0)}", author.get("name"), video.get("text", "")[:40])
    print("Charged USD:", res["meta"]["billing"]["amount"])
```

### 2. Search Xiaohongshu / RedNote notes (`xiaohongshu.notes.search` — `$0.02` / page)

Use `client.paginate()` to follow `data.next` (`cursor`, `search_id`, `search_session_id`) automatically across pages:

```python
from xtikapi import XTikClient

with XTikClient() as client:
    for page in client.paginate(
        "xiaohongshu.notes.search",
        {"keyword": "咖啡机测评", "time_filter": "一周内"},
        max_pages=2,          # Up to 2 pages (~40 notes, $0.04 max total)
        max_price_usd=0.02,   # Cap each page call at $0.02
    ):
        for note in page["data"]["items"]:
            print(note["id"], note.get("likeCount", 0), note.get("title") or note.get("text", "")[:30])
```

### 3. Look up a TikTok account (`tiktok.accounts.detail` — `$0.002` / call)

```python
from xtikapi import XTikClient

with XTikClient() as client:
    res = client.call(
        "tiktok.accounts.detail",
        {"uniqueId": "nasa"},
        max_price_usd=0.002,
    )
    profile = res["data"]
    print(f"@{profile.get('username')} ({profile.get('name')}) — followers: {profile.get('followers'):,}")
```

*(Tip: calling `tiktok.videos.list` with `{"id": "nasa", "limit": 20}` also costs `$0.002` and returns both the latest ~20 videos and `author.followers` in one request.)*

### 4. Read X (Twitter) posts from an account (`x.posts.list` — `$0.002` / call)

```python
from xtikapi import XTikClient

with XTikClient() as client:
    res = client.call(
        "x.posts.list",
        {"screen_name": "OpenAI"},
        max_price_usd=0.002,
    )
    for post in res["data"]["items"][:5]:
        print(post["createdAt"], f"views={post.get('viewCount', 0)}", post.get("text", "")[:60])
```

### 5. Fetch Weibo Hot Search trending list (`weibo.trends.hot` — `$0.002` / call)

```python
from xtikapi import XTikClient

with XTikClient() as client:
    res = client.call("weibo.trends.hot", max_price_usd=0.002)
    for item in res["data"]["items"][:10]:
        print(f"#{item.get('rank')} {item['title']} (heat: {item.get('heat')})")
```

---

## Async Client, Catalog Discovery & Error Handling

```python
import asyncio
from xtikapi import AsyncXTikClient, XTikError

async def main() -> None:
    async with AsyncXTikClient() as client:
        # Free local search over the 257-endpoint catalog (no key or charge)
        matches = await client.search_catalog("comments", platform="douyin", limit=3)
        print([m["id"] for m in matches])

        try:
            res = await client.call(
                "x.posts.search",
                {"keyword": "mcp server"},
                max_price_usd=0.002,
                idempotency_key="x-mcp-search-20261224-01",  # Free retry within 24h
            )
            print("Fetched items:", len(res["data"]["items"]))
        except XTikError as err:
            # err.charged is False on 4xx/5xx errors, timeouts, and price caps
            print(err.code, err.status, f"charged={err.charged}", f"retry={err.retry}", err.request_id)

asyncio.run(main())
```

---

## 中文说明

`xtikapi` 是 **[XTikAPI](https://xtikapi.com/zh)** 的官方 Python SDK（同时支持同步 `XTikClient` 与异步 `AsyncXTikClient`）。不用维护各平台 Cookie、签名或代理池，**一个 API Key 即可读取 21 个国内外主流社交平台的 257 个公开数据接口**，所有平台统一返回 `{ data, meta }` JSON 结构。

### 核心特点与计费规则

- **覆盖 21 个平台（257 个接口）**：抖音（含巨量算数）、小红书、微信公众号、微信视频号、微信搜一搜、快手、B 站、微博、知乎、今日头条、巨量星图、小红书蒲公英，以及 TikTok、YouTube、Instagram、X（Twitter）、Reddit、Threads、Telegram、LinkedIn、Lemon8。
- **按次计费，`$0.002` 起**：没有月费套餐，预充值美元余额永不过期（`$10` 起充，单笔充 `$100` 额外赠送 10%）。完整目录价见 [xtikapi.com/zh/pricing](https://xtikapi.com/zh/pricing)。
- **失败不扣费**：超时、上游报错、参数错误或超出 `max_price_usd`（`X-Max-Price`）单次限价均不扣费；传入 `idempotency_key`（`Idempotency-Key`）可在 24 小时内免费幂等重试。
- **免费试用 `$0.20`**：注册并验证邮箱即送 **`$0.20` 试用额度**（无需绑卡，按 `$0.002`/次可调用 100 次）。

### 安装与环境变量

支持 Python 3.9+：

```bash
pip install xtikapi
export XTIKAPI_API_KEY="dk_你的密钥"
```

### 常见任务与单价速查

| 常见需求 | 接口 ID | 每次调用价格 | 说明 |
| :--- | :--- | :--- | :--- |
| **抖音搜视频** | `douyin.videos.search` | **`$0.02`** | 按关键词搜抖音视频，支持 `client.paginate` 自动翻页 |
| **小红书搜笔记** | `xiaohongshu.notes.search` | **`$0.02`** | 按关键词、笔记类型、发布时间筛选小红书笔记（每页约 20 条） |
| **TikTok 查账号** | `tiktok.accounts.detail` | **`$0.002`** | 传 `uniqueId` 查公开资料与粉丝数；`tiktok.videos.list`（`$0.002`）一次同时拿最近视频和粉丝数 |
| **X（推特）读帖子** | `x.posts.list` / `x.posts.search` | **`$0.002`** | 按 `screen_name` 读账号时间线或按关键词搜推文（每页约 20 条） |
| **微博热搜及多平台热榜** | `weibo.trends.hot` / `douyin.trends.hot` | **`$0.002`** | 微博、抖音、知乎、B站、快手、TikTok 热榜均为 `$0.002`/次；小红书热榜 `xiaohongshu.trends.hot` 为 `$0.02`/次 |
| **公众号 / 视频号文章与视频** | `wechat_mp.posts.list` / `wechat_channels.videos.search` | **`$0.02`** | 读取公众号历史文章列表、搜视频号公开视频 |

```python
from xtikapi import XTikClient

client = XTikClient()  # 默认读取环境变量 XTIKAPI_API_KEY

# 1) 抖音搜视频（$0.02/次）
douyin = client.call("douyin.videos.search", {"keyword": "露营装备"}, max_price_usd=0.02)

# 2) 小红书搜笔记（$0.02/次）
xhs = client.call("xiaohongshu.notes.search", {"keyword": "咖啡机测评"}, max_price_usd=0.02)

# 3) TikTok 查账号（$0.002/次）
tt = client.call("tiktok.accounts.detail", {"uniqueId": "nasa"}, max_price_usd=0.002)

# 4) X 读账号帖子（$0.002/次）
tweets = client.call("x.posts.list", {"screen_name": "OpenAI"}, max_price_usd=0.002)

# 5) 微博实时热搜（$0.002/次）
hot = client.call("weibo.trends.hot", max_price_usd=0.002)
print(hot["data"]["items"][0])
```

---

## Companion Packages & Links

- **MCP Server (`xtikapi-mcp`)**: `uvx xtikapi-mcp` or remote Streamable HTTP `https://xtikapi.com/v1/mcp` — [Setup guide](https://xtikapi.com/mcp)
- **LangChain / LangGraph (`langchain-xtikapi`)**: `pip install langchain-xtikapi`
- **API Catalog**: [xtikapi.com/apis](https://xtikapi.com/apis) · [Machine-readable catalog (`/v1/catalog`)](https://xtikapi.com/v1/catalog)
- **Pricing**: [xtikapi.com/pricing](https://xtikapi.com/pricing) · [`/llms.txt`](https://xtikapi.com/llms.txt)
- **Daily Trending Archive (free web view)**: [xtikapi.com/trends](https://xtikapi.com/trends) ([中文热榜存档](https://xtikapi.com/zh/trends))
- **Support**: `support@xtikapi.com`
