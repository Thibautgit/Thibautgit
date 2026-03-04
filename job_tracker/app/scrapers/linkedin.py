"""
LinkedIn public job search scraper.
Uses LinkedIn's public (no-login) job search endpoint.
Note: LinkedIn may rate-limit or block aggressive scraping.
Use responsibly with sufficient delays.
"""
import re
from datetime import datetime, timedelta
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper, safe_get
from config import MAX_JOBS_PER_SOURCE

BASE_URL = "https://www.linkedin.com/jobs/search/?"


def _parse_posted_date(text: str) -> datetime | None:
    text = text.strip().lower()
    now = datetime.utcnow()
    try:
        if "second" in text or "minute" in text:
            return now
        if "hour" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(hours=n)
        if "day" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(days=n)
        if "week" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(weeks=n)
        if "month" in text:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(days=n * 30)
    except Exception:
        pass
    return None


class LinkedInScraper(BaseScraper):
    source_type = "linkedin"

    def fetch_jobs(self) -> list[dict]:
        params = {
            "keywords": self.keywords,
            "location": "Remote" if self.remote_only else self.location,
            "f_WT": "2" if self.remote_only else "",  # remote filter
            "sortBy": "DD",  # date descending
        }
        url = BASE_URL + urlencode({k: v for k, v in params.items() if v})

        resp = safe_get(url)
        if not resp:
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        job_cards = soup.select("div.base-card")[:MAX_JOBS_PER_SOURCE]

        jobs = []
        for card in job_cards:
            try:
                title_el = card.select_one("h3.base-search-card__title")
                company_el = card.select_one("h4.base-search-card__subtitle")
                location_el = card.select_one("span.job-search-card__location")
                link_el = card.select_one("a.base-card__full-link")
                date_el = card.select_one("time")

                title = title_el.get_text(strip=True) if title_el else "Unknown"
                company = company_el.get_text(strip=True) if company_el else ""
                location = location_el.get_text(strip=True) if location_el else ""
                href = link_el["href"].split("?")[0] if link_el else ""
                posted_date = _parse_posted_date(date_el.get_text()) if date_el else None

                if not href:
                    continue

                jobs.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": href,
                    "description": "",
                    "posted_date": posted_date,
                    "source": "linkedin",
                })
            except Exception as e:
                print(f"[linkedin] Error parsing card: {e}")
                continue

        print(f"[linkedin] Found {len(jobs)} jobs")
        return jobs
