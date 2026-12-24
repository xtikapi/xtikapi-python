# xtikapi-mcp — Social Media Data MCP Server (`uvx xtikapi-mcp`)

Zero-dependency Python `stdio` Model Context Protocol (MCP) bridge for **[XTikAPI](https://xtikapi.com/mcp)** (`https://xtikapi.com/v1/mcp`). Gives Claude, Cursor, Claude Code, Codex, Windsurf, and custom MCP agents live read-only access to **21 social media platforms** and **257 normalized endpoints** with one API key.

- **21 platforms (Chinese + global)**: Douyin (抖音), Xiaohongshu / RedNote (小红书), WeChat Official Accounts (公众号), WeChat Channels (视频号), WeChat Search (微信搜一搜), Kuaishou (快手), Bilibili (B站), Weibo (微博), Zhihu (知乎), Toutiao (今日头条), Xingtu (巨量星图), Pugongying (蒲公英), TikTok, YouTube, Instagram, X (Twitter), Reddit, Threads, Telegram, LinkedIn, and Lemon8.
- **94.4% fewer tokens for LLMs**: Measured across 180 live endpoint recordings (`5.58M` raw platform tokens vs `~310k` tokens via XTikAPI MCP; **Douyin saves 97.5%**, **TikTok saves 97.1%**), keeping your agent's context window clean.
- **4 compact MCP tools** (instead of flooding the model with 257 tool schemas at startup):
  - `find` (**free**) — search endpoints by natural-language intent or platform;
  - `describe` (**free**) — inspect required/optional parameters and exact USD price before calling;
  - `call` (**`$0.002`–`$0.10` per call**) — execute an endpoint and return normalized data; failed calls are **not charged**;
  - `account` (**free**) — check remaining USD balance.
- **No monthly plan + `$0.20` free trial**: Verify your email at [xtikapi.com](https://xtikapi.com/settings/apikeys) for `$0.20` in trial credit (up to 100 calls at `$0.002`, no card required). Prepaid balance never expires.

---

## Two Ways to Connect

### Option A: Remote Streamable HTTP (no local install)

Clients that support remote Streamable HTTP + OAuth (ChatGPT, Claude web/desktop, Claude Code, Cursor, Codex) can connect directly to `https://xtikapi.com/v1/mcp` (either sign in via OAuth in the browser or send `Authorization: Bearer dk_your_key`). See [xtikapi.com/mcp](https://xtikapi.com/mcp).

```bash
claude mcp add --transport http xtikapi https://xtikapi.com/v1/mcp \
  --header "Authorization: Bearer dk_your_api_key_here"
```

### Option B: Local `stdio` Bridge via `uvx xtikapi-mcp` (this package)

Pure Python 3.9+ standard library (`dependencies = []`). Ideal for `stdio`-only MCP hosts or keeping `XTIKAPI_API_KEY` in local environment configs:

```json
{
  "mcpServers": {
    "xtikapi": {
      "command": "uvx",
      "args": ["xtikapi-mcp"],
      "env": {
        "XTIKAPI_API_KEY": "dk_your_api_key_here"
      }
    }
  }
}
```

Or install with `pip`:

```bash
pip install xtikapi-mcp
XTIKAPI_API_KEY="dk_your_api_key_here" xtikapi-mcp
```

---

## Runnable Examples (5 Core Platforms & Per-Call Prices)

Your MCP agent discovers endpoints with `find` / `describe` (free) and executes them via `call`. You can also invoke `McpBridge` directly in Python to test tool calls locally:

```python
import json
import os
from xtikapi_mcp import McpBridge

bridge = McpBridge(api_key=os.environ["XTIKAPI_API_KEY"])

def mcp_call(endpoint_id: str, params: dict) -> dict:
    req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "call",
            "arguments": {"endpoint": endpoint_id, "params": params},
        },
    }
    responses = bridge.forward(json.dumps(req))
    return json.loads(responses[0])

# 1. Search Douyin videos (`douyin.videos.search` — $0.02 / call)
print(mcp_call("douyin.videos.search", {"keyword": "露营装备"}))

# 2. Search Xiaohongshu / RedNote notes (`xiaohongshu.notes.search` — $0.02 / call)
print(mcp_call("xiaohongshu.notes.search", {"keyword": "咖啡机测评"}))

# 3. Look up a TikTok account (`tiktok.accounts.detail` — $0.002 / call)
print(mcp_call("tiktok.accounts.detail", {"uniqueId": "nasa"}))

# 4. Read X (Twitter) posts from an account (`x.posts.list` — $0.002 / call)
print(mcp_call("x.posts.list", {"screen_name": "OpenAI"}))

# 5. Fetch Weibo Hot Search trending list (`weibo.trends.hot` — $0.002 / call)
print(mcp_call("weibo.trends.hot", {}))
```

| Task | MCP `call` `endpoint` | `params` | Price / Call |
| :--- | :--- | :--- | :--- |
| **Search Douyin videos** | `douyin.videos.search` | `{"keyword": "露营装备"}` | **`$0.02`** |
| **Search Xiaohongshu notes** | `xiaohongshu.notes.search` | `{"keyword": "咖啡机测评"}` | **`$0.02`** |
| **Look up a TikTok account** | `tiktok.accounts.detail` | `{"uniqueId": "nasa"}` | **`$0.002`** |
| **Read X (Twitter) posts** | `x.posts.list` | `{"screen_name": "OpenAI"}` | **`$0.002`** |
| **Fetch Weibo Hot Search** | `weibo.trends.hot` | `{}` | **`$0.002`** |

---

## 中文说明

`xtikapi-mcp` 是 **[XTikAPI MCP 服务器](https://xtikapi.com/zh/mcp)**（`https://xtikapi.com/v1/mcp`）的零依赖 Python `stdio` 桥接包（只用 Python 3.9+ 标准库，无需安装第三方依赖）。配置好一个 API Key，就能让 Claude Desktop、Cursor、Claude Code、Codex、Windsurf 等 AI 客户端直接读取 **21 个国内外社交平台的 257 个公开数据接口**。

### 为什么适合给大模型用？

- **实测节省 94.4% Token**：基于 180 个真实接口录制响应实测，各平台原始 JSON 共约 `558 万` token（22.4 MB），经 XTikAPI MCP 精简归一化后仅约 `31 万` token（其中**抖音省 97.5%**、**TikTok 省 97.1%**），避免一次性塞爆上下文窗口。
- **4 个聚合工具按需检索**：只暴露 `find`（免费搜接口）、`describe`（免费看参数和单价）、`call`（按次调用扣费）、`account`（免费查余额），不在启动时向模型注入两百多个工具定义。
- **按次付费，`$0.002` 起，失败不扣费**：覆盖抖音、小红书、公众号、视频号、微信搜一搜、快手、B 站、微博、知乎、今日头条、星图、蒲公英、TikTok、YouTube、Instagram、X、Reddit、Threads、Telegram、LinkedIn、Lemon8。无月费，余额不过期；新邮箱验证后送 **`$0.20` 免费试用额度**（不用绑卡）。

### 快速接入

支持远程 HTTP / OAuth 的客户端可直接填写 `https://xtikapi.com/v1/mcp`（详见 [xtikapi.com/zh/mcp](https://xtikapi.com/zh/mcp)）。需要本地 `stdio` 方式启动的客户端，在 MCP 配置文件中加入：

```json
{
  "mcpServers": {
    "xtikapi": {
      "command": "uvx",
      "args": ["xtikapi-mcp"],
      "env": {
        "XTIKAPI_API_KEY": "dk_你的密钥"
      }
    }
  }
}
```

### 5 个常用平台调用示例与单价

接入后可以直接用自然语言让 Agent 调用（Agent 会先免费调 `find`/`describe` 核对参数，再调 `call`）：

1. **抖音搜视频**（`douyin.videos.search`，**`$0.02`/次**）：参数 `{"keyword": "露营装备"}`
2. **小红书搜笔记**（`xiaohongshu.notes.search`，**`$0.02`/次**）：参数 `{"keyword": "咖啡机测评"}`
3. **TikTok 查账号**（`tiktok.accounts.detail`，**`$0.002`/次**）：参数 `{"uniqueId": "nasa"}`
4. **X（推特）读帖子**（`x.posts.list`，**`$0.002`/次**）：参数 `{"screen_name": "OpenAI"}`
5. **微博实时热搜**（`weibo.trends.hot`，**`$0.002`/次**）：无必填参数 `{}`

---

## Links

- **MCP Setup Guide**: [xtikapi.com/mcp](https://xtikapi.com/mcp) ([中文指南](https://xtikapi.com/zh/mcp))
- **Python SDK**: [`pip install xtikapi`](https://pypi.org/project/xtikapi/)
- **LangChain Toolkit**: [`pip install langchain-xtikapi`](https://pypi.org/project/langchain-xtikapi/)
- **Pricing & Catalog**: [xtikapi.com/pricing](https://xtikapi.com/pricing) · [xtikapi.com/apis](https://xtikapi.com/apis) · [`/llms.txt`](https://xtikapi.com/llms.txt)
