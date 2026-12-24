#!/usr/bin/env python3
"""
Archive a daily snapshot of trending lists across 7 platforms to dated JSON and
CSV files (one JSON + one CSV per platform, plus a combined CSV):

- Weibo Hot Search (`weibo.trends.hot`)               — $0.002 / call
- Douyin Hot List (`douyin.trends.hot`)               — $0.002 / call
- Xiaohongshu Trending (`xiaohongshu.trends.hot`)     — $0.02  / call
- Zhihu Hot List (`zhihu.trends.hot`)                 — $0.002 / call
- Bilibili Trending Searches (`bilibili.trends.hot`)  — $0.002 / call
- Kuaishou Hot List (`kuaishou.trends.hot`)           — $0.002 / call
- TikTok Trending (`tiktok.trends.hot`)               — $0.002 / call

All 7 boards cost $0.032 per run (~$0.96/month at 1 snapshot/day). The 6 boards
excluding Xiaohongshu cost $0.012 per run (~$0.36/month).

Usage:
    export XTIKAPI_KEY="dk_your_key_here"
    python daily_hot_trends.py --out-dir ./snapshots
    python daily_hot_trends.py --platforms weibo,douyin,xiaohongshu
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests

BASE_URL = "https://xtikapi.com"
TIMEOUT_SECONDS = 60
BEIJING_TZ = timezone(timedelta(hours=8))

CSV_FIELDS = ["date", "fetched_at", "platform", "rank", "title", "heat", "url"]

BOARDS: dict[str, dict[str, Any]] = {
    "weibo": {
        "label": "Weibo Hot Search (微博热搜)",
        "endpoint": "weibo.trends.hot",
        "path": "/v1/weibo/trends/hot",
        "params": {},
        "price_usd": 0.002,
        "search_url": lambda title: f"https://s.weibo.com/weibo?q={quote(f'#{title}#')}",
    },
    "douyin": {
        "label": "Douyin Hot List (抖音热榜)",
        "endpoint": "douyin.trends.hot",
        "path": "/v1/douyin/trends/hot",
        "params": {},
        "price_usd": 0.002,
        "search_url": lambda title: f"https://www.douyin.com/search/{quote(title)}",
    },
    "xiaohongshu": {
        "label": "Xiaohongshu Trending (小红书热搜)",
        "endpoint": "xiaohongshu.trends.hot",
        "path": "/v1/xiaohongshu/trends/hot",
        "params": {},
        "price_usd": 0.02,
        "search_url": lambda title: f"https://www.xiaohongshu.com/search_result?keyword={quote(title)}",
    },
    "zhihu": {
        "label": "Zhihu Hot List (知乎热榜)",
        "endpoint": "zhihu.trends.hot",
        "path": "/v1/zhihu/trends/hot",
        "params": {},
        "price_usd": 0.002,
        "search_url": lambda title: f"https://www.zhihu.com/search?type=content&q={quote(title)}",
    },
    "bilibili": {
        "label": "Bilibili Trending Searches (B站热搜)",
        "endpoint": "bilibili.trends.hot",
        "path": "/v1/bilibili/trends/hot",
        "params": {"limit": 50},
        "price_usd": 0.002,
        "search_url": lambda title: f"https://search.bilibili.com/all?keyword={quote(title)}",
    },
    "kuaishou": {
        "label": "Kuaishou Hot List (快手热榜)",
        "endpoint": "kuaishou.trends.hot",
        "path": "/v1/kuaishou/trends/hot",
        "params": {},
        "price_usd": 0.002,
        "search_url": lambda title: f"https://www.kuaishou.com/search/video?searchKey={quote(title)}",
    },
    "tiktok": {
        "label": "TikTok Trending (TikTok 热门)",
        "endpoint": "tiktok.trends.hot",
        "path": "/v1/tiktok/trends/hot",
        "params": {},
        "price_usd": 0.002,
        "search_url": lambda title: f"https://www.tiktok.com/search?q={quote(title)}",
    },
}


def get_api_key() -> str:
    api_key = os.environ.get("XTIKAPI_KEY", "").strip()
    if not api_key:
        sys.exit(
            "Error: XTIKAPI_KEY environment variable is not set.\n"
            "Set it first: export XTIKAPI_KEY='dk_your_key_here'"
        )
    return api_key


def parse_platforms(raw_tokens: list[str]) -> list[str]:
    """Accept comma-separated ('weibo,douyin') or space-separated ('weibo douyin') names."""
    valid = list(BOARDS.keys())
    selected: list[str] = []
    for token in raw_tokens:
        for part in token.split(","):
            name = part.strip().lower()
            if not name:
                continue
            if name == "all":
                for p in valid:
                    if p not in selected:
                        selected.append(p)
                continue
            if name not in BOARDS:
                sys.exit(
                    f"Error: unknown platform {name!r}. "
                    f"Choose from: {', '.join(valid)} (or 'all')."
                )
            if name not in selected:
                selected.append(name)
    return selected or valid


def fetch_board(platform: str, api_key: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    board = BOARDS[platform]
    resp = requests.get(
        f"{BASE_URL}{board['path']}",
        params=board["params"] or None,
        headers={
            "Authorization": f"Bearer {api_key}",
            "X-Max-Price": str(board["price_usd"]),
        },
        timeout=TIMEOUT_SECONDS,
    )
    payload = resp.json()
    if resp.status_code != 200:
        err = payload.get("error", {})
        req_id = payload.get("meta", {}).get("request_id", "-")
        raise RuntimeError(
            f"{platform} failed with HTTP {resp.status_code} "
            f"[{err.get('code', 'error')}]: {err.get('message', resp.text)} "
            f"(charged={err.get('charged', False)}, request_id={req_id})"
        )

    raw_items = payload.get("data", {}).get("items") or []
    # Weibo/Douyin include explicit ranks (with rank 0 or omitted rank on a pinned
    # top item); boards where `rank` is in `meta.unavailable` are 1-indexed by position.
    has_explicit_rank = any(
        isinstance(it.get("rank"), (int, float)) for it in raw_items
    )

    normalized_items: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_items):
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        rank_raw = item.get("rank")
        if isinstance(rank_raw, (int, float)):
            rank = int(rank_raw)
        else:
            rank = idx if has_explicit_rank else idx + 1

        heat_raw = item.get("heat")
        heat = int(heat_raw) if isinstance(heat_raw, (int, float)) else None
        url = item.get("url") or board["search_url"](title)
        normalized_items.append(
            {
                "platform": platform,
                "rank": rank,
                "title": title,
                "heat": heat,
                "url": url,
            }
        )

    meta = payload.get("meta") or {}
    return normalized_items, meta


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    # utf-8-sig writes a UTF-8 BOM so Excel opens Chinese titles cleanly.
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def archive_trends(platforms: list[str], out_dir: Path) -> dict[str, Any]:
    api_key = get_api_key()
    now_bj = datetime.now(BEIJING_TZ)
    day_str = now_bj.strftime("%Y-%m-%d")
    fetched_at = now_bj.isoformat(timespec="seconds")

    day_dir = out_dir / day_str
    day_dir.mkdir(parents=True, exist_ok=True)

    combined_rows: list[dict[str, Any]] = []
    total_cost = 0.0
    balance: float | None = None
    summary: dict[str, Any] = {
        "date_beijing": day_str,
        "fetched_at": fetched_at,
        "platforms": {},
    }

    for platform in platforms:
        board = BOARDS[platform]
        items, meta = fetch_board(platform, api_key)
        billing = meta.get("billing") or {}
        charged = float(billing.get("amount") or 0.0)
        total_cost += charged
        balance = billing.get("balance", balance)

        json_path = day_dir / f"{platform}.json"
        snapshot = {
            "platform": platform,
            "endpoint": board["endpoint"],
            "date": day_str,
            "fetched_at": fetched_at,
            "request_id": meta.get("request_id"),
            "unavailable": meta.get("unavailable", []),
            "count": len(items),
            "items": items,
        }
        json_path.write_text(
            json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        platform_rows = [
            {
                "date": day_str,
                "fetched_at": fetched_at,
                "platform": row["platform"],
                "rank": row["rank"],
                "title": row["title"],
                "heat": "" if row["heat"] is None else row["heat"],
                "url": row["url"],
            }
            for row in items
        ]
        platform_csv_path = day_dir / f"{platform}.csv"
        write_csv(platform_csv_path, platform_rows)
        combined_rows.extend(platform_rows)

        summary["platforms"][platform] = {
            "count": len(items),
            "charged_usd": charged,
            "json_file": str(json_path),
            "csv_file": str(platform_csv_path),
            "top3": items[:3],
        }

    combined_csv_path = day_dir / "hot_trends.csv"
    write_csv(combined_csv_path, combined_rows)

    summary["csv_file"] = str(combined_csv_path)
    summary["total_charged_usd"] = round(total_cost, 6)
    summary["remaining_balance_usd"] = balance
    return summary


def main() -> None:
    valid_names = ",".join(BOARDS.keys())
    parser = argparse.ArgumentParser(
        description=(
            "Save today's trending lists (Weibo, Douyin, Xiaohongshu, Zhihu, "
            "Bilibili, Kuaishou, TikTok) to per-platform JSON and CSV files."
        )
    )
    parser.add_argument(
        "--platforms",
        nargs="+",
        default=list(BOARDS.keys()),
        help=(
            f"Comma- or space-separated platforms to archive "
            f"(available: {valid_names}; default: all 7)"
        ),
    )
    parser.add_argument(
        "--out-dir",
        default="./snapshots",
        help="Directory to store dated snapshot folders (default: ./snapshots)",
    )
    args = parser.parse_args()

    platforms = parse_platforms(args.platforms)
    summary = archive_trends(platforms, Path(args.out_dir))

    print(f"Archived date (Beijing): {summary['date_beijing']} ({summary['fetched_at']})")
    print("-" * 68)
    for platform, info in summary["platforms"].items():
        print(
            f"[{BOARDS[platform]['label']}] {info['count']} items | "
            f"${info['charged_usd']:.3f} -> {info['json_file']}, {info['csv_file']}"
        )
        for item in info["top3"]:
            heat_str = f" (heat: {item['heat']:,})" if item["heat"] else ""
            print(f"  #{item['rank']} {item['title']}{heat_str}")
    print("-" * 68)
    print(f"Combined CSV : {summary['csv_file']}")
    print(
        f"Total cost   : ${summary['total_charged_usd']:.3f} "
        f"(remaining balance: ${summary['remaining_balance_usd']})"
    )


if __name__ == "__main__":
    main()
