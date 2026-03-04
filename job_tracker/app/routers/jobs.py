from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Job, SearchProfile
from app.schemas import JobOut

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    db: AsyncSession = Depends(get_db),
    search: str = "",
    source: str = "",
    saved: str = "",
    remote: str = "",
    days: str = "",
    profile_id: str = "",
):
    # Load search profiles
    profiles_result = await db.execute(select(SearchProfile))
    profiles = profiles_result.scalars().all()

    # Load active profile for defaults
    active_profile = None
    if profile_id:
        p_result = await db.execute(select(SearchProfile).where(SearchProfile.id == int(profile_id)))
        active_profile = p_result.scalar_one_or_none()
    else:
        p_result = await db.execute(select(SearchProfile).where(SearchProfile.is_active == True))
        active_profile = p_result.scalar_one_or_none()

    query = select(Job).where(Job.is_dismissed == False)

    if saved == "1":
        query = query.where(Job.is_saved == True)

    if search:
        query = query.where(
            (Job.title.ilike(f"%{search}%")) |
            (Job.company.ilike(f"%{search}%")) |
            (Job.description.ilike(f"%{search}%"))
        )

    if source:
        query = query.where(Job.source == source)

    if remote == "1":
        query = query.where(Job.location.ilike("%remote%"))

    if days:
        try:
            cutoff = datetime.utcnow() - timedelta(days=int(days))
            query = query.where(Job.scraped_at >= cutoff)
        except ValueError:
            pass

    query = query.order_by(Job.is_new.desc(), Job.scraped_at.desc())

    result = await db.execute(query)
    jobs = result.scalars().all()

    # Stats
    new_count_result = await db.execute(select(func.count()).select_from(Job).where(Job.is_new == True, Job.is_dismissed == False))
    new_count = new_count_result.scalar()

    total_result = await db.execute(select(func.count()).select_from(Job).where(Job.is_dismissed == False))
    total_count = total_result.scalar()

    return templates.TemplateResponse("index.html", {
        "request": request,
        "jobs": jobs,
        "profiles": profiles,
        "active_profile": active_profile,
        "new_count": new_count,
        "total_count": total_count,
        "filters": {
            "search": search,
            "source": source,
            "saved": saved,
            "remote": remote,
            "days": days,
            "profile_id": profile_id,
        },
    })


@router.get("/api/jobs", response_class=JSONResponse)
async def api_jobs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Job).where(Job.is_dismissed == False).order_by(Job.scraped_at.desc()).limit(200)
    )
    jobs = result.scalars().all()
    return [JobOut.model_validate(j).model_dump(mode="json") for j in jobs]


@router.post("/jobs/{job_id}/seen")
async def mark_seen(job_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if job:
        job.is_new = False
        await db.commit()
    return {"ok": True}


@router.post("/jobs/{job_id}/save")
async def toggle_save(job_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if job:
        job.is_saved = not job.is_saved
        await db.commit()
    return {"ok": True, "is_saved": job.is_saved if job else False}


@router.post("/jobs/{job_id}/dismiss")
async def dismiss_job(job_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if job:
        job.is_dismissed = True
        job.is_new = False
        await db.commit()
    return {"ok": True}


@router.post("/jobs/mark-all-seen")
async def mark_all_seen(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.is_new == True))
    jobs = result.scalars().all()
    for job in jobs:
        job.is_new = False
    await db.commit()
    return {"ok": True, "count": len(jobs)}
