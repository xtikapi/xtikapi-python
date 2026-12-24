# Social Media Data Examples (Python)

Three small, standalone Python scripts for common public social media data tasks using [XTikAPI](https://xtikapi.com):

1. **[`tiktok_engagement.py`](./tiktok_engagement.py)** — Fetch a public TikTok profile's latest videos and calculate engagement rates (`tiktok.videos.list`).
2. **[`xiaohongshu_search_csv.py`](./xiaohongshu_search_csv.py)** — Search Xiaohongshu (RedNote) notes by keyword with cursor pagination and export an Excel-ready CSV (`xiaohongshu.notes.search`).
3. **[`daily_hot_trends.py`](./daily_hot_trends.py)** — Archive daily trending lists across **7 platforms** (Weibo, Douyin, Xiaohongshu, Zhihu, Bilibili, Kuaishou, TikTok) as dated per-platform JSON + CSV files.

Each script depends only on `requests` and reads your API key from the `XTIKAPI_KEY` environment variable.

---

## Pricing Per Call

Prices below come directly from [xtikapi.com/pricing](https://xtikapi.com/pricing) and [`/v1/catalog`](https://xtikapi.com/v1/catalog):

| Script | Endpoint ID | HTTP Path | Price per Call | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `tiktok_engagement.py` | `tiktok.videos.list` | `GET /v1/tiktok/videos/list` | **$0.002** | Returns ~20 latest videos **plus** author profile & follower count in one call. (Falls back to `tiktok.accounts.detail`, $0.002, only if the user has 0 public videos.) |
| `xiaohongshu_search_csv.py` | `xiaohongshu.notes.search` | `GET /v1/xiaohongshu/notes/search` | **$0.02** | Returns one search page (~20 notes) plus `data.next` pagination tokens. |
| `daily_hot_trends.py` | `weibo.trends.hot` | `GET /v1/weibo/trends/hot` | **$0.002** | Weibo Hot Search (微博热搜); includes `rank`, `title`, `heat`. |
| `daily_hot_trends.py` | `douyin.trends.hot` | `GET /v1/douyin/trends/hot` | **$0.002** | Douyin Hot List (抖音热榜); includes `id`, `rank`, `title`, `heat`. |
| `daily_hot_trends.py` | `xiaohongshu.trends.hot` | `GET /v1/xiaohongshu/trends/hot` | **$0.02** | Xiaohongshu Trending (小红书热搜); includes `id`, `title`, `heat`. |
| `daily_hot_trends.py` | `zhihu.trends.hot` | `GET /v1/zhihu/trends/hot` | **$0.002** | Zhihu Hot List (知乎热榜); includes `id`, `title`, direct `url`. |
| `daily_hot_trends.py` | `bilibili.trends.hot` | `GET /v1/bilibili/trends/hot` | **$0.002** | Bilibili Trending Searches (B站热搜, `limit=50`); includes `title`. |
| `daily_hot_trends.py` | `kuaishou.trends.hot` | `GET /v1/kuaishou/trends/hot` | **$0.002** | Kuaishou Hot List (快手热榜); includes `id`, `title`, `heat`. |
| `daily_hot_trends.py` | `tiktok.trends.hot` | `GET /v1/tiktok/trends/hot` | **$0.002** | TikTok Trending (TikTok 热门); includes `title`. |

- **Daily archiving cost**: All 7 boards cost **$0.032/run** (~$0.96/month at once a day); the 6 boards excluding Xiaohongshu cost **$0.012/run** (~$0.36/month); Weibo + Douyin alone cost **$0.004/run** (~$0.12/month).
- **No monthly subscription**: Pay per HTTP 200 response; prepaid balance never expires (top-ups start at $10).
- **Errors are free**: Timeouts, HTTP 4xx/5xx errors, and calls stopped by the `X-Max-Price` header are not billed.
- **Free trial**: Verifying your email on [xtikapi.com](https://xtikapi.com/docs) grants **$0.20** of one-time trial credit (enough for 100 `$0.002` calls or 6 full 7-platform trend runs).
- **Browse without code**: If you just want to read today's or past trending boards in a browser, check the free daily archive at [xtikapi.com/trends](https://xtikapi.com/trends) ([中文版](https://xtikapi.com/zh/trends)).

---

## Setup

Requires Python 3.9+.

```bash
pip install -r requirements.txt
export XTIKAPI_KEY="dk_your_api_key_here"
```

> Never hardcode your key in source files. All three scripts read `os.environ["XTIKAPI_KEY"]`.

---

## 1. TikTok Profile & Engagement Rate (`tiktok_engagement.py`)

Fetches a public TikTok creator's recent videos and computes:
- **Engagement rate by views**: `(likes + comments + shares) / views` — the standard TikTok benchmark because most reach comes from the For You feed rather than followers.
- **Engagement rate by followers**: `avg_interactions_per_video / followers`.
- **Views-to-followers ratio** and **posting cadence** (videos/week).

### Run

```bash
python tiktok_engagement.py khaby.lame --limit 20

# Or pass a full profile URL and output JSON:
python tiktok_engagement.py "https://www.tiktok.com/@nasa" --json
```

### Sample Output

```text
Account     : @example_user (Example name)
Followers   : 96,960,460
Bio         : Example text
------------------------------------------------------------
Sample      : 2 latest videos
Avg views   : 409,856
Avg actions : 5,237 likes · 1,637 comments · 550 shares
ER by views : 1.81%  [(likes + comments + shares) / views]
ER by fans  : 0.01%  [avg interactions / followers]
Views/fans  : 0.42%
Cadence     : 4.5 videos/week
------------------------------------------------------------
  1. [2026-11-15] 504,419 views | 5,160 likes | Example text
  2. [2026-11-14] 315,294 views | 5,314 likes | Example text
------------------------------------------------------------
API cost    : $0.002 (remaining balance: $4.998)
```

Underlying normalized JSON item returned by `GET /v1/tiktok/videos/list` (from [xtikapi.com/apis/tiktok/videos/list](https://xtikapi.com/apis/tiktok/videos/list)):

```json
{
  "data": {
    "items": [
      {
        "id": "0772583299362998350",
        "url": "https://example.com/link",
        "text": "Example text",
        "author": {
          "id": "xx1xxxxxxxxxx1xxxxxxxxxxxxxx_xx1xxxxxx0xxxxxxxxxxxxxxxx",
          "username": "example_user",
          "name": "Example name",
          "avatar": "https://example.com/image.jpg",
          "followers": 96960460,
          "description": "Example text"
        },
        "createdAt": "2026-11-15T14:40:20.000Z",
        "likeCount": 5160,
        "commentCount": 1865,
        "shareCount": 575,
        "viewCount": 504419,
        "cover": "https://example.com/image.jpg"
      }
    ],
    "has_more": true,
    "next": {
      "cursor": 1792509783359
    }
  },
  "meta": {
    "request_id": "example",
    "endpoint": "tiktok.videos.list",
    "normalized": true,
    "unavailable": [],
    "billing": {
      "charged": true,
      "amount": 0.002,
      "balance": 4.98
    }
  }
}
```

---

## 2. Xiaohongshu Keyword Search to CSV (`xiaohongshu_search_csv.py`)

Searches Xiaohongshu notes by keyword, follows `data.next` (`cursor`, `search_id`, `search_session_id`) across pages, deduplicates by `note_id`, and writes a `utf-8-sig` CSV file that opens cleanly in Excel without Chinese character encoding issues.

### Run

```bash
# Fetch 1 page (~20 notes, $0.02)
python xiaohongshu_search_csv.py "露营装备" --out camping_notes.csv

# Fetch 3 pages (~60 notes, $0.06) filtered to posts from the last 7 days
python xiaohongshu_search_csv.py "咖啡机测评" --pages 3 --time-filter "一周内" --out coffee_notes.csv
```

### Sample Output

```text
[Page 1/2] fetched 20 items (20 unique) | charged $0.020
[Page 2/2] fetched 20 items (20 unique) | charged $0.020
------------------------------------------------------------
Saved 40 notes to /path/to/camping_notes.csv
Total API cost: $0.040 (remaining balance: $4.94)
```

Underlying normalized JSON shape from `GET /v1/xiaohongshu/notes/search` ([docs](https://xtikapi.com/apis/xiaohongshu/notes/search)):

```json
{
  "data": {
    "items": [
      {
        "id": "9xxx0910963074187x97x2xx",
        "text": "Example text",
        "title": "Example title",
        "author": {
          "id": "8xx820xx07xx841x90x89x7x",
          "username": "example_user",
          "name": "Example name",
          "avatar": "https://example.com/image.jpg"
        },
        "createdAt": "2026-09-20T07:55:20.000Z",
        "likeCount": 4345,
        "commentCount": 509,
        "cover": "https://example.com/image.jpg",
        "url": "https://example.com/link"
      }
    ],
    "has_more": true,
    "next": {
      "cursor": 2,
      "search_id": "c5e82e60378d4867",
      "search_session_id": "65cf7c03c16c…"
    }
  },
  "meta": {
    "request_id": "example",
    "endpoint": "xiaohongshu.notes.search",
    "normalized": true,
    "unavailable": ["shareCount", "viewCount"],
    "billing": {
      "charged": true,
      "amount": 0.02,
      "balance": 4.98
    }
  }
}
```

---

## 3. Daily Multi-Platform Hot Trends Archiver (`daily_hot_trends.py`)

Fetches live trending boards across **Weibo, Douyin, Xiaohongshu, Zhihu, Bilibili, Kuaishou, and TikTok**, stamps them with the Beijing calendar date (`UTC+8`), and writes per-platform JSON + CSV files alongside a combined CSV:
- `snapshots/YYYY-MM-DD/<platform>.json`
- `snapshots/YYYY-MM-DD/<platform>.csv` (`utf-8-sig` for Excel)
- `snapshots/YYYY-MM-DD/hot_trends.csv` (all selected platforms combined)

### Run Manually

```bash
# Archive all 7 platforms ($0.032 total)
python daily_hot_trends.py --out-dir ./snapshots

# Select specific platforms (comma-separated; $0.024 total):
python daily_hot_trends.py --platforms weibo,douyin,xiaohongshu

# Archive only the six $0.002 boards ($0.012 total):
python daily_hot_trends.py --platforms weibo,douyin,zhihu,bilibili,kuaishou,tiktok
```

### Run Daily via `cron`

```cron
# Every day at 22:00 Beijing time (adjust for your server's timezone)
0 22 * * * XTIKAPI_KEY="dk_your_api_key_here" /usr/bin/python3 /path/to/daily_hot_trends.py --platforms weibo,douyin,xiaohongshu,zhihu,bilibili,kuaishou,tiktok --out-dir /path/to/snapshots >> /var/log/hot_trends.log 2>&1
```

### Sample Output

```text
Archived date (Beijing): 2026-12-24 (2026-12-24T22:00:03+08:00)
--------------------------------------------------------------------
[Weibo Hot Search (微博热搜)] 50 items | $0.002 -> snapshots/2026-12-24/weibo.json, snapshots/2026-12-24/weibo.csv
  #0 Example title (heat: 1,360,989)
  #1 Example title (heat: 1,280,770)
[Douyin Hot List (抖音热榜)] 50 items | $0.002 -> snapshots/2026-12-24/douyin.json, snapshots/2026-12-24/douyin.csv
  #0 Example title
  #1 Example title (heat: 12,089,894)
[Xiaohongshu Trending (小红书热搜)] 20 items | $0.020 -> snapshots/2026-12-24/xiaohongshu.json, snapshots/2026-12-24/xiaohongshu.csv
  #1 Example title (heat: 22,877,645)
  #2 Example title (heat: 21,683,925)
--------------------------------------------------------------------
Combined CSV : snapshots/2026-12-24/hot_trends.csv
Total cost   : $0.024 (remaining balance: $4.956)
```

---

## License

[MIT](./LICENSE)
