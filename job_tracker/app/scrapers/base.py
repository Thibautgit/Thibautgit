import random
import time
from abc import ABC, abstractmethod
from datetime import datetime

import requests
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import REQUEST_DELAY_SECONDS, USER_AGENTS


def get_headers() -> dict:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }


def safe_get(url: str, timeout: int = 15) -> requests.Response | None:
    try:
        time.sleep(REQUEST_DELAY_SECONDS + random.uniform(0, 1))
        resp = requests.get(url, headers=get_headers(), timeout=timeout)
        resp.raise_for_status()
        return resp
    except Exception as e:
        print(f"[scraper] Request failed for {url}: {e}")
        return None


class BaseScraper(ABC):
    source_type: str = ""

    def __init__(self, keywords: str = "", location: str = "", remote_only: bool = False):
        self.keywords = keywords
        self.location = location
        self.remote_only = remote_only

    @abstractmethod
    def fetch_jobs(self) -> list[dict]:
        """Return a list of dicts with keys: title, company, location, url, description, posted_date, source"""
        ...

    async def run(self, db: AsyncSession) -> int:
        """Scrape and persist jobs. Returns count of NEW jobs added."""
        from app.models import Job

        jobs = self.fetch_jobs()
        new_count = 0
        for job in jobs:
            url = job.get("url", "").strip()
            if not url:
                continue
            existing = await db.execute(select(Job).where(Job.url == url))
            if existing.scalar_one_or_none():
                continue
            db_job = Job(
                title=job.get("title", "Unknown").strip(),
                company=job.get("company", "").strip(),
                location=job.get("location", "").strip(),
                url=url,
                source=job.get("source", self.source_type),
                description=job.get("description", "").strip(),
                posted_date=job.get("posted_date"),
                is_new=True,
                is_saved=False,
                is_dismissed=False,
                scraped_at=datetime.utcnow(),
            )
            db.add(db_job)
            new_count += 1
        await db.commit()
        return new_count
