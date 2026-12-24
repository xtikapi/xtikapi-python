#!/usr/bin/env python3
"""
Search Xiaohongshu (RedNote) notes by keyword and export results to a CSV file
using `xiaohongshu.notes.search` ($0.02 per page, ~20 notes per page).

Usage:
    export XTIKAPI_KEY="dk_your_key_here"
    python xiaohongshu_search_csv.py "露营装备" --pages 2 --out xhs_camping.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests

BASE_URL = "https://xtikapi.com"
ENDPOINT_PATH = "/v1/xiaohongshu/notes/search"
TIMEOUT_SECONDS = 60

CSV_COLUMNS = [
    "note_id",
    "title",
    "text",
    "author_name",
    "author_username",
    "author_id",
    "like_count",
    "comment_count",
    "created_at",
    "url",
    "cover",
]


def get_api_key() -> str:
    api_key = os.environ.get("XTIKAPI_KEY", "").strip()
    if not api_key:
        sys.exit(
            "Error: XTIKAPI_KEY environment variable is not set.\n"
            "Set it first: export XTIKAPI_KEY='dk_your_key_here'"
        )
    return api_key


def normalize_row(item: dict[str, Any]) -> dict[str, Any]:
    author = item.get("author") or {}
    return {
        "note_id": item.get("id") or "",
        "title": item.get("title") or "",
        "text": (item.get("text") or "").replace("\r\n", "\n").strip(),
        "author_name": author.get("name") or "",
        "author_username": author.get("username") or "",
        "author_id": author.get("id") or "",
        "like_count": item.get("likeCount", 0),
        "comment_count": item.get("commentCount", 0),
        "created_at": item.get("createdAt") or "",
        "url": item.get("url") or "",
        "cover": item.get("cover") or "",
    }


def search_notes(
    keyword: str,
    pages: int = 1,
    note_type: str = "",
    time_filter: str = "",
    sort: str = "",
    max_price_per_call: float = 0.02,
) -> tuple[list[dict[str, Any]], float, float | None]:
    api_key = get_api_key()
    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-Max-Price": str(max_price_per_call),
    }

    params: dict[str, Any] = {"keyword": keyword}
    if note_type:
        params["note_type"] = note_type
    if time_filter:
        params["time_filter"] = time_filter
    if sort:
        params["sort"] = sort

    seen_ids: set[str] = set()
    rows: list[dict[str, Any]] = []
    total_charged = 0.0
    balance: float | None = None

    for page_idx in range(1, pages + 1):
        resp = requests.get(
            f"{BASE_URL}{ENDPOINT_PATH}",
            params=params,
            headers=headers,
            timeout=TIMEOUT_SECONDS,
        )
        payload = resp.json()
        if resp.status_code != 200:
            err = payload.get("error", {})
            req_id = payload.get("meta", {}).get("request_id", "-")
            raise RuntimeError(
                f"Page {page_idx} failed with HTTP {resp.status_code} "
                f"[{err.get('code', 'error')}]: {err.get('message', resp.text)} "
                f"(charged={err.get('charged', False)}, request_id={req_id})"
            )

        data = payload.get("data") or {}
        items = data.get("items") or []
        billing = payload.get("meta", {}).get("billing") or {}
        charged = float(billing.get("amount") or 0.0)
        total_charged += charged
        balance = billing.get("balance", balance)

        added = 0
        for item in items:
            note_id = str(item.get("id") or "")
            if note_id and note_id in seen_ids:
                continue
            if note_id:
                seen_ids.add(note_id)
            rows.append(normalize_row(item))
            added += 1

        print(
            f"[Page {page_idx}/{pages}] fetched {len(items)} items "
            f"({added} unique) | charged ${charged:.3f}"
        )

        next_params = data.get("next")
        if not data.get("has_more") or not isinstance(next_params, dict):
            break

        # Pass `cursor`, `search_id`, and `search_session_id` from `data.next`.
        params.update(next_params)
        if page_idx < pages:
            time.sleep(0.3)

    return rows, round(total_charged, 6), balance


def write_csv(rows: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig writes a UTF-8 BOM so Excel opens Chinese text cleanly.
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Search Xiaohongshu notes by keyword and export to CSV."
    )
    parser.add_argument("keyword", help="Search keyword, e.g. '露营装备' or '咖啡机测评'")
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        help="Maximum number of pages to fetch (~20 notes/page, $0.02/page; default: 1)",
    )
    parser.add_argument(
        "--note-type",
        default="",
        help="Optional note type filter: 不限 | 普通笔记 | 视频笔记 | 直播笔记",
    )
    parser.add_argument(
        "--time-filter",
        default="",
        help="Optional publish window: 不限 | 一天内 | 一周内 | 半年内",
    )
    parser.add_argument(
        "--sort",
        default="",
        help="Optional sort order passed to xiaohongshu.notes.search",
    )
    parser.add_argument(
        "--out",
        default="xiaohongshu_notes.csv",
        help="Output CSV path (default: xiaohongshu_notes.csv)",
    )
    args = parser.parse_args()

    if args.pages < 1:
        sys.exit("Error: --pages must be >= 1")

    rows, total_charged, balance = search_notes(
        keyword=args.keyword,
        pages=args.pages,
        note_type=args.note_type,
        time_filter=args.time_filter,
        sort=args.sort,
    )
    out_path = Path(args.out)
    write_csv(rows, out_path)

    print("-" * 60)
    print(f"Saved {len(rows)} notes to {out_path.resolve()}")
    print(f"Total API cost: ${total_charged:.3f} (remaining balance: ${balance})")


if __name__ == "__main__":
    main()
