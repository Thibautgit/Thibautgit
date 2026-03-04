"""
Glassdoor job search scraper.
Note: Glassdoor has strong bot detection. This works on a best-effort basis
using their public job listings page.
"""
from datetime import datetime, timedelta
import re
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper, safe_get
from config import MAX_JOBS_PER_SOURCE

BASE_URL = "https://www.glassdoor.com/Job/jobs.htm?"


def _parse_posted_date(text: str) -> datetime | None:
    text = text.strip().lower()
    now = datetime.utcnow()
    try:
        if "today" in text or "just" in text:
            return now
        if "hour" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(hours=n)
        if "day" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(days=n)
        if "30d+" in text or "30+" in text:
            return now - timedelta(days=30)
    except Exception:
        pass
    return None


class GlassdoorScraper(BaseScraper):
    source_type = "glassdoor"

    def fetch_jobs(self) -> list[dict]:
        params = {
            "sc.keyword": self.keywords,
            "locT": "N" if self.remote_only else "C",
            "locId": "",
            "jobType": "",
        }
        url = BASE_URL + urlencode({k: v for k, v in params.items() if v})

        resp = safe_get(url)
        if not resp:
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        cards = soup.select("li.react-job-listing")[:MAX_JOBS_PER_SOURCE]
        if not cards:
            cards = soup.select("li[data-test='jobListing']")[:MAX_JOBS_PER_SOURCE]

        jobs = []
        for card in cards:
            try:
                title_el = card.select_one("a[data-test='job-title']") or card.select_one("a.job-title")
                company_el = card.select_one("div.job-search-key-l93ebi") or card.select_one("[data-test='employer-short-name']")
                location_el = card.select_one("div.job-search-key-iii9i7") or card.select_one("[data-test='emp-location']")
                date_el = card.select_one("div[data-test='listing-age']") or card.select_one("div.listing-age")

                title = title_el.get_text(strip=True) if title_el else "Unknown"
                company = company_el.get_text(strip=True) if company_el else ""
                location = location_el.get_text(strip=True) if location_el else ""
                posted_date = _parse_posted_date(date_el.get_text()) if date_el else None

                href = ""
                if title_el:
                    raw = title_el.get("href", "")
                    if raw.startswith("/"):
                        href = "https://www.glassdoor.com" + raw
                    elif raw.startswith("http"):
                        href = raw

                if not href:
                    continue

                jobs.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": href,
                    "description": "",
                    "posted_date": posted_date,
                    "source": "glassdoor",
                })
            except Exception as e:
                print(f"[glassdoor] Error parsing card: {e}")
                continue

        print(f"[glassdoor] Found {len(jobs)} jobs")
        return jobs
