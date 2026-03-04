"""
Hacker News "Who's Hiring" scraper.
Uses the HN Algolia search API — no anti-bot issues, clean JSON.
Finds the latest monthly "Ask HN: Who is hiring?" thread and parses top-level comments.
"""
import re
from datetime import datetime

import requests

from app.scrapers.base import BaseScraper, get_headers

HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search?query=Ask+HN+Who+is+hiring&tags=ask_hn&hitsPerPage=3"
HN_ITEM_URL = "https://hn.algolia.com/api/v1/items/{item_id}"


class HackerNewsScraper(BaseScraper):
    source_type = "hackernews"

    def _get_latest_thread_id(self) -> str | None:
        try:
            resp = requests.get(HN_SEARCH_URL, headers=get_headers(), timeout=10)
            data = resp.json()
            for hit in data.get("hits", []):
                title = hit.get("title", "")
                if "who is hiring" in title.lower() or "who's hiring" in title.lower():
                    return hit.get("objectID")
        except Exception as e:
            print(f"[hackernews] Failed to get thread ID: {e}")
        return None

    def fetch_jobs(self) -> list[dict]:
        thread_id = self._get_latest_thread_id()
        if not thread_id:
            print("[hackernews] Could not find Who's Hiring thread")
            return []

        try:
            resp = requests.get(HN_ITEM_URL.format(item_id=thread_id), headers=get_headers(), timeout=15)
            data = resp.json()
        except Exception as e:
            print(f"[hackernews] Failed to fetch thread: {e}")
            return []

        jobs = []
        kw_lower = [k.strip().lower() for k in self.keywords.split(",") if k.strip()]
        loc_lower = self.location.strip().lower()

        for comment in data.get("children", []):
            text = comment.get("text", "") or ""
            if not text:
                continue

            # Filter by keywords
            if kw_lower and not any(kw in text.lower() for kw in kw_lower):
                continue

            # Filter by location / remote
            if self.remote_only and "remote" not in text.lower():
                continue
            elif loc_lower and loc_lower not in text.lower() and "remote" not in text.lower():
                continue

            # Extract a rough title from the first line
            first_line = re.sub(r"<[^>]+>", "", text.split("\n")[0])[:200]
            hn_url = f"https://news.ycombinator.com/item?id={comment.get('objectID', comment.get('id', ''))}"

            try:
                created_at = datetime.fromtimestamp(comment.get("created_at_i", 0))
            except Exception:
                created_at = None

            # Extract URLs from the comment text
            urls_found = re.findall(r'href="([^"]+)"', text)
            apply_url = urls_found[0] if urls_found else hn_url

            jobs.append({
                "title": first_line,
                "company": "",
                "location": "Remote" if "remote" in text.lower() else "",
                "url": hn_url,
                "description": re.sub(r"<[^>]+>", " ", text)[:1000],
                "posted_date": created_at,
                "source": "hackernews",
            })

        print(f"[hackernews] Found {len(jobs)} matching jobs")
        return jobs
