#!/usr/bin/env python3
"""
Fetch a public TikTok profile's latest videos and calculate engagement rates
with a single API call to `tiktok.videos.list` ($0.002 per call).

Usage:
    export XTIKAPI_KEY="dk_your_key_here"
    python tiktok_engagement.py khaby.lame --limit 20
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from typing import Any

import requests

BASE_URL = "https://xtikapi.com"
TIMEOUT_SECONDS = 60


def parse_username(raw: str) -> str:
    """Accept '@nasa', 'nasa', or 'https://www.tiktok.com/@nasa'."""
    text = raw.strip()
    match = re.match(
        r"^(?:https?://)?(?:www\.|m\.)?tiktok\.com/@([^/?#\s]+)",
        text,
        re.IGNORECASE,
    )
    if match:
        text = match.group(1)
    text = text.lstrip("@")
    if not text:
        raise ValueError(f"Invalid TikTok username or profile URL: {raw!r}")
    return text


def get_api_key() -> str:
    api_key = os.environ.get("XTIKAPI_KEY", "").strip()
    if not api_key:
        sys.exit(
            "Error: XTIKAPI_KEY environment variable is not set.\n"
            "Set it first: export XTIKAPI_KEY='dk_your_key_here'"
        )
    return api_key


def call_endpoint(
    path: str,
    params: dict[str, Any],
    api_key: str,
    max_price: float | None = 0.01,
) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {api_key}"}
    if max_price is not None:
        headers["X-Max-Price"] = str(max_price)

    resp = requests.get(
        f"{BASE_URL}{path}",
        params=params,
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )
    payload = resp.json()
    if resp.status_code != 200:
        err = payload.get("error", {})
        req_id = payload.get("meta", {}).get("request_id", "-")
        raise RuntimeError(
            f"HTTP {resp.status_code} [{err.get('code', 'error')}]: "
            f"{err.get('message', resp.text)} "
            f"(charged={err.get('charged', False)}, request_id={req_id})"
        )
    return payload


def compute_metrics(items: list[dict[str, Any]], followers: int) -> dict[str, Any]:
    """Calculate view-based and follower-based engagement rates from normalized items."""
    n = len(items)
    if n == 0:
        return {
            "videos_analyzed": 0,
            "avg_views": 0,
            "avg_likes": 0,
            "avg_comments": 0,
            "avg_shares": 0,
            "engagement_by_views_pct": None,
            "engagement_by_followers_pct": None,
            "views_to_followers_pct": None,
            "videos_per_week": None,
        }

    total_views = sum(int(v.get("viewCount") or 0) for v in items)
    total_likes = sum(int(v.get("likeCount") or 0) for v in items)
    total_comments = sum(int(v.get("commentCount") or 0) for v in items)
    total_shares = sum(int(v.get("shareCount") or 0) for v in items)
    total_interactions = total_likes + total_comments + total_shares

    avg_views = total_views / n
    avg_interactions = total_interactions / n

    er_by_views = (
        round((total_interactions / total_views) * 100, 2)
        if total_views > 0
        else None
    )
    er_by_followers = (
        round((avg_interactions / followers) * 100, 2)
        if followers > 0
        else None
    )
    views_to_followers = (
        round((avg_views / followers) * 100, 2) if followers > 0 else None
    )

    timestamps: list[float] = []
    for v in items:
        created = v.get("createdAt")
        if isinstance(created, str) and created:
            try:
                dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                timestamps.append(dt.timestamp())
            except ValueError:
                pass
    timestamps.sort(reverse=True)

    videos_per_week: float | None = None
    if len(timestamps) >= 2:
        span_days = (timestamps[0] - timestamps[-1]) / 86400.0
        if span_days >= 1.0:
            videos_per_week = round(((len(timestamps) - 1) / span_days) * 7.0, 1)

    return {
        "videos_analyzed": n,
        "avg_views": round(avg_views),
        "avg_likes": round(total_likes / n),
        "avg_comments": round(total_comments / n),
        "avg_shares": round(total_shares / n),
        "engagement_by_views_pct": er_by_views,
        "engagement_by_followers_pct": er_by_followers,
        "views_to_followers_pct": views_to_followers,
        "videos_per_week": videos_per_week,
    }


def analyze_tiktok_account(username_or_url: str, limit: int = 20) -> dict[str, Any]:
    username = parse_username(username_or_url)
    api_key = get_api_key()

    # One call ($0.002) returns both the latest videos and author profile metadata.
    res = call_endpoint(
        "/v1/tiktok/videos/list",
        {"id": username, "limit": limit},
        api_key=api_key,
    )
    items: list[dict[str, Any]] = res.get("data", {}).get("items", [])
    total_cost = float(res.get("meta", {}).get("billing", {}).get("amount", 0.0))
    balance = res.get("meta", {}).get("billing", {}).get("balance")

    author: dict[str, Any] = items[0].get("author", {}) if items else {}

    # Fallback if the account exists on TikTok but has 0 public videos ($0.002).
    if not author:
        profile_res = call_endpoint(
            "/v1/tiktok/accounts/detail",
            {"uniqueId": username},
            api_key=api_key,
        )
        author = profile_res.get("data") or {}
        billing = profile_res.get("meta", {}).get("billing", {})
        total_cost += float(billing.get("amount", 0.0))
        balance = billing.get("balance", balance)

    followers = int(author.get("followers") or 0)
    metrics = compute_metrics(items, followers)

    return {
        "account": {
            "username": author.get("username") or username,
            "name": author.get("name") or "",
            "followers": followers,
            "description": author.get("description") or "",
        },
        "metrics": metrics,
        "recent_videos": [
            {
                "id": v.get("id"),
                "created_at": v.get("createdAt"),
                "views": v.get("viewCount", 0),
                "likes": v.get("likeCount", 0),
                "comments": v.get("commentCount", 0),
                "shares": v.get("shareCount", 0),
                "text": (v.get("text") or "").replace("\n", " ")[:80],
                "url": v.get("url"),
            }
            for v in items[:5]
        ],
        "billing": {
            "charged_usd": round(total_cost, 6),
            "remaining_balance_usd": balance,
        },
    }


def print_report(result: dict[str, Any]) -> None:
    acc = result["account"]
    m = result["metrics"]
    bill = result["billing"]

    print(f"Account     : @{acc['username']} ({acc['name']})")
    print(f"Followers   : {acc['followers']:,}")
    if acc["description"]:
        bio = acc["description"].replace("\n", " ")
        print(f"Bio         : {bio[:100]}")
    print("-" * 60)
    print(f"Sample      : {m['videos_analyzed']} latest videos")
    print(f"Avg views   : {m['avg_views']:,}")
    print(
        f"Avg actions : {m['avg_likes']:,} likes · "
        f"{m['avg_comments']:,} comments · {m['avg_shares']:,} shares"
    )
    er_views = (
        f"{m['engagement_by_views_pct']:.2f}%"
        if m["engagement_by_views_pct"] is not None
        else "N/A"
    )
    er_followers = (
        f"{m['engagement_by_followers_pct']:.2f}%"
        if m["engagement_by_followers_pct"] is not None
        else "N/A"
    )
    vtf = (
        f"{m['views_to_followers_pct']:.2f}%"
        if m["views_to_followers_pct"] is not None
        else "N/A"
    )
    cadence = (
        f"{m['videos_per_week']} videos/week"
        if m["videos_per_week"] is not None
        else "N/A"
    )
    print(f"ER by views : {er_views}  [(likes + comments + shares) / views]")
    print(f"ER by fans  : {er_followers}  [avg interactions / followers]")
    print(f"Views/fans  : {vtf}")
    print(f"Cadence     : {cadence}")
    print("-" * 60)
    for idx, v in enumerate(result["recent_videos"], start=1):
        date_str = (v["created_at"] or "")[:10]
        print(
            f"  {idx}. [{date_str}] {v['views']:,} views | "
            f"{v['likes']:,} likes | {v['text']}"
        )
    print("-" * 60)
    print(
        f"API cost    : ${bill['charged_usd']:.3f} "
        f"(remaining balance: ${bill['remaining_balance_usd']})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch a TikTok account's profile and engagement rate via XTikAPI."
    )
    parser.add_argument(
        "username",
        help="TikTok username or profile link (e.g. khaby.lame or https://www.tiktok.com/@nasa)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Number of recent videos to sample (default: 20)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON output instead of human-readable report",
    )
    args = parser.parse_args()

    result = analyze_tiktok_account(args.username, limit=args.limit)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_report(result)


if __name__ == "__main__":
    main()
