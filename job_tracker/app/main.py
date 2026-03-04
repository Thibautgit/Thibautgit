import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import init_db, AsyncSessionLocal
from app.routers import jobs, sources, profiles
from app.scheduler import start_scheduler, stop_scheduler

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


async def seed_defaults():
    """Seed default sources and a default search profile on first run."""
    from app.models import Source, SearchProfile
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        # Check if already seeded
        source_count = await db.execute(select(Source))
        if source_count.scalars().first():
            return

        default_sources = [
            Source(name="Hacker News – Who's Hiring", type="hackernews", base_url="", is_active=True),
            Source(name="LinkedIn Jobs", type="linkedin", base_url="https://www.linkedin.com/jobs/search/", is_active=False),
            Source(name="Indeed", type="indeed", base_url="https://www.indeed.com/jobs", is_active=False),
            Source(name="Glassdoor", type="glassdoor", base_url="https://www.glassdoor.com/Job/jobs.htm", is_active=False),
        ]
        for s in default_sources:
            db.add(s)

        # Check if a default profile exists
        profile_count = await db.execute(select(SearchProfile))
        if not profile_count.scalars().first():
            default_profile = SearchProfile(
                name="Default",
                keywords="Product Manager",
                location="",
                remote_only=False,
                max_days_old=30,
                is_active=True,
            )
            db.add(default_profile)

        await db.commit()
        print("[startup] Default sources and profile seeded.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed_defaults()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="Job Tracker", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

app.include_router(jobs.router)
app.include_router(sources.router)
app.include_router(profiles.router)
