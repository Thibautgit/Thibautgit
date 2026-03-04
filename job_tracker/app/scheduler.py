"""
Background scheduler using APScheduler.
Runs a full scrape of all active sources every SCRAPE_INTERVAL_HOURS hours.
"""
import asyncio
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.database import AsyncSessionLocal
from config import SCRAPE_INTERVAL_HOURS

scheduler = AsyncIOScheduler()


async def run_scrape_for_source(source, profile):
    """Run the appropriate scraper for a given source + profile."""
    from app.scrapers.hackernews import HackerNewsScraper
    from app.scrapers.linkedin import LinkedInScraper
    from app.scrapers.indeed import IndeedScraper
    from app.scrapers.glassdoor import GlassdoorScraper
    from app.scrapers.custom import CustomScraper

    scraper_map = {
        "hackernews": HackerNewsScraper,
        "linkedin": LinkedInScraper,
        "indeed": IndeedScraper,
        "glassdoor": GlassdoorScraper,
    }

    keywords = profile.keywords if profile else ""
    location = profile.location if profile else ""
    remote_only = profile.remote_only if profile else False

    if source.type == "custom":
        scraper = CustomScraper(
            url=source.base_url,
            css_selectors=source.css_selectors,
            keywords=keywords,
            location=location,
            remote_only=remote_only,
        )
    else:
        scraper_cls = scraper_map.get(source.type)
        if not scraper_cls:
            print(f"[scheduler] Unknown source type: {source.type}")
            return 0
        scraper = scraper_cls(keywords=keywords, location=location, remote_only=remote_only)

    async with AsyncSessionLocal() as db:
        try:
            count = await scraper.run(db)
            # Update last_scraped
            source.last_scraped = datetime.utcnow()
            db.add(source)
            await db.commit()
            print(f"[scheduler] {source.name}: +{count} new jobs")
            return count
        except Exception as e:
            print(f"[scheduler] Error scraping {source.name}: {e}")
            return 0


async def scrape_all():
    """Scrape all active sources using the active search profile."""
    from app.models import Source, SearchProfile

    async with AsyncSessionLocal() as db:
        sources_result = await db.execute(select(Source).where(Source.is_active == True))
        sources = sources_result.scalars().all()

        profile_result = await db.execute(select(SearchProfile).where(SearchProfile.is_active == True))
        profile = profile_result.scalar_one_or_none()

    total = 0
    for source in sources:
        count = await run_scrape_for_source(source, profile)
        total += count

    print(f"[scheduler] Scrape complete. Total new jobs: {total}")
    return total


def start_scheduler():
    scheduler.add_job(
        scrape_all,
        trigger="interval",
        hours=SCRAPE_INTERVAL_HOURS,
        id="scrape_all",
        replace_existing=True,
    )
    scheduler.start()
    print(f"[scheduler] Started — scraping every {SCRAPE_INTERVAL_HOURS}h")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
