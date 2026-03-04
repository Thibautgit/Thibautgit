"""
Generic scraper for custom user-provided URLs.
The user can supply CSS selectors for: job card container, title, company, location, link.
Falls back to extracting all <a> tags if no selectors provided.
CSS selectors are stored as JSON in the Source.css_selectors field.
Example selectors JSON:
{
  "card": "div.job-card",
  "title": "h2.title",
  "company": "span.company",
  "location": "span.location",
  "link": "a.apply-link"
}
"""
import json
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper, safe_get
from config import MAX_JOBS_PER_SOURCE


class CustomScraper(BaseScraper):
    source_type = "custom"

    def __init__(self, url: str, css_selectors: str = "{}", **kwargs):
        super().__init__(**kwargs)
        self.url = url
        try:
            self.selectors = json.loads(css_selectors)
        except Exception:
            self.selectors = {}

    def fetch_jobs(self) -> list[dict]:
        resp = safe_get(self.url)
        if not resp:
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        jobs = []

        card_sel = self.selectors.get("card")
        title_sel = self.selectors.get("title")
        company_sel = self.selectors.get("company")
        location_sel = self.selectors.get("location")
        link_sel = self.selectors.get("link")

        if card_sel:
            cards = soup.select(card_sel)[:MAX_JOBS_PER_SOURCE]
            for card in cards:
                try:
                    title = card.select_one(title_sel).get_text(strip=True) if title_sel else "Unknown"
                    company = card.select_one(company_sel).get_text(strip=True) if company_sel else ""
                    location = card.select_one(location_sel).get_text(strip=True) if location_sel else ""
                    link_el = card.select_one(link_sel) if link_sel else card.select_one("a")
                    href = link_el["href"] if link_el else ""
                    if href and not href.startswith("http"):
                        href = urljoin(self.url, href)

                    if not href:
                        continue

                    kw_lower = [k.strip().lower() for k in self.keywords.split(",") if k.strip()]
                    text_content = card.get_text().lower()
                    if kw_lower and not any(kw in text_content for kw in kw_lower):
                        continue

                    jobs.append({
                        "title": title,
                        "company": company,
                        "location": location,
                        "url": href,
                        "description": card.get_text(strip=True)[:500],
                        "posted_date": None,
                        "source": "custom",
                    })
                except Exception as e:
                    print(f"[custom] Error parsing card: {e}")
                    continue
        else:
            # Fallback: extract all links that look job-like
            kw_lower = [k.strip().lower() for k in self.keywords.split(",") if k.strip()]
            for a in soup.select("a")[:MAX_JOBS_PER_SOURCE * 3]:
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if not text or not href or len(text) < 5:
                    continue
                if href and not href.startswith("http"):
                    href = urljoin(self.url, href)
                if kw_lower and not any(kw in text.lower() for kw in kw_lower):
                    continue
                jobs.append({
                    "title": text[:200],
                    "company": "",
                    "location": "",
                    "url": href,
                    "description": "",
                    "posted_date": None,
                    "source": "custom",
                })
                if len(jobs) >= MAX_JOBS_PER_SOURCE:
                    break

        print(f"[custom:{self.url[:50]}] Found {len(jobs)} jobs")
        return jobs
