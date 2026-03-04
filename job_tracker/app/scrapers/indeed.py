"""
Indeed job search scraper.
Note: Indeed uses bot detection. This scraper works on a best-effort basis.
If blocked, try increasing REQUEST_DELAY_SECONDS in config.py.
"""
import re
from datetime import datetime, timedelta
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper, safe_get
from config import MAX_JOBS_PER_SOURCE

BASE_URL = "https://www.indeed.com/jobs?"


def _parse_posted_date(text: str) -> datetime | None:
    text = text.strip().lower()
    now = datetime.utcnow()
    try:
        if "just posted" in text or "today" in text:
            return now
        if "hour" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(hours=n)
        if "day" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(days=n)
        if "30+" in text:
            return now - timedelta(days=30)
    except Exception:
        pass
    return None


class IndeedScraper(BaseScraper):
    source_type = "indeed"

    def fetch_jobs(self) -> list[dict]:
        params = {
            "q": self.keywords,
            "l": "Remote" if self.remote_only else self.location,
            "sort": "date",
            "fromage": "7",  # last 7 days
        }
        url = BASE_URL + urlencode({k: v for k, v in params.items() if v})

        resp = safe_get(url)
        if not resp:
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        # Indeed uses td#resultsCol or div.job_seen_beacon
        cards = soup.select("div.job_seen_beacon")[:MAX_JOBS_PER_SOURCE]
        if not cards:
            cards = soup.select("div.jobsearch-SerpJobCard")[:MAX_JOBS_PER_SOURCE]

        jobs = []
        for card in cards:
            try:
                title_el = card.select_one("h2.jobTitle span") or card.select_one("a.jobtitle")
                company_el = card.select_one("span.companyName") or card.select_one("span.company")
                location_el = card.select_one("div.companyLocation") or card.select_one("span.location")
                link_el = card.select_one("a[id^='job_']") or card.select_one("a.jobtitle")
                date_el = card.select_one("span.date") or card.select_one("span.dutyage")
                snippet_el = card.select_one("div.job-snippet") or card.select_one("div.summary")

                title = title_el.get_text(strip=True) if title_el else "Unknown"
                company = company_el.get_text(strip=True) if company_el else ""
                location = location_el.get_text(strip=True) if location_el else ""
                description = snippet_el.get_text(strip=True) if snippet_el else ""
                posted_date = _parse_posted_date(date_el.get_text()) if date_el else None

                href = ""
                if link_el:
                    raw = link_el.get("href", "")
                    if raw.startswith("/"):
                        href = "https://www.indeed.com" + raw
                    else:
                        href = raw

                if not href:
                    continue

                jobs.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": href,
                    "description": description,
                    "posted_date": posted_date,
                    "source": "indeed",
                })
            except Exception as e:
                print(f"[indeed] Error parsing card: {e}")
                continue

        print(f"[indeed] Found {len(jobs)} jobs")
        return jobs
