from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import SearchProfile

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/profiles", response_class=HTMLResponse)
async def profiles_page(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SearchProfile))
    profiles = result.scalars().all()
    return templates.TemplateResponse("profiles.html", {"request": request, "profiles": profiles})


@router.post("/profiles")
async def create_profile(
    name: str = Form(...),
    keywords: str = Form(""),
    location: str = Form(""),
    remote_only: str = Form("off"),
    max_days_old: int = Form(30),
    is_active: str = Form("off"),
    db: AsyncSession = Depends(get_db),
):
    # If setting this as active, deactivate others
    if is_active == "on":
        result = await db.execute(select(SearchProfile).where(SearchProfile.is_active == True))
        for p in result.scalars().all():
            p.is_active = False

    profile = SearchProfile(
        name=name,
        keywords=keywords,
        location=location,
        remote_only=(remote_only == "on"),
        max_days_old=max_days_old,
        is_active=(is_active == "on"),
    )
    db.add(profile)
    await db.commit()
    return RedirectResponse("/profiles", status_code=303)


@router.post("/profiles/{profile_id}/activate")
async def activate_profile(profile_id: int, db: AsyncSession = Depends(get_db)):
    # Deactivate all
    result = await db.execute(select(SearchProfile))
    for p in result.scalars().all():
        p.is_active = False

    # Activate selected
    result = await db.execute(select(SearchProfile).where(SearchProfile.id == profile_id))
    profile = result.scalar_one_or_none()
    if profile:
        profile.is_active = True
    await db.commit()
    return RedirectResponse("/profiles", status_code=303)


@router.post("/profiles/{profile_id}/delete")
async def delete_profile(profile_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SearchProfile).where(SearchProfile.id == profile_id))
    profile = result.scalar_one_or_none()
    if profile:
        await db.delete(profile)
        await db.commit()
    return RedirectResponse("/profiles", status_code=303)


@router.post("/profiles/{profile_id}/update")
async def update_profile(
    profile_id: int,
    name: str = Form(...),
    keywords: str = Form(""),
    location: str = Form(""),
    remote_only: str = Form("off"),
    max_days_old: int = Form(30),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SearchProfile).where(SearchProfile.id == profile_id))
    profile = result.scalar_one_or_none()
    if profile:
        profile.name = name
        profile.keywords = keywords
        profile.location = location
        profile.remote_only = (remote_only == "on")
        profile.max_days_old = max_days_old
        await db.commit()
    return RedirectResponse("/profiles", status_code=303)
