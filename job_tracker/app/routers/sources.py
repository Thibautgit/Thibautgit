from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Source

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/sources", response_class=HTMLResponse)
async def sources_page(request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Source).order_by(Source.type, Source.name))
    sources = result.scalars().all()
    return templates.TemplateResponse("sources.html", {"request": request, "sources": sources})


@router.post("/sources")
async def create_source(
    request: Request,
    name: str = Form(...),
    type: str = Form(...),
    base_url: str = Form(""),
    css_selectors: str = Form("{}"),
    is_active: str = Form("off"),
    db: AsyncSession = Depends(get_db),
):
    source = Source(
        name=name,
        type=type,
        base_url=base_url,
        css_selectors=css_selectors or "{}",
        is_active=(is_active == "on"),
    )
    db.add(source)
    await db.commit()
    return RedirectResponse("/sources", status_code=303)


@router.post("/sources/{source_id}/toggle")
async def toggle_source(source_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Source).where(Source.id == source_id))
    source = result.scalar_one_or_none()
    if source:
        source.is_active = not source.is_active
        await db.commit()
    return RedirectResponse("/sources", status_code=303)


@router.post("/sources/{source_id}/delete")
async def delete_source(source_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Source).where(Source.id == source_id))
    source = result.scalar_one_or_none()
    if source:
        await db.delete(source)
        await db.commit()
    return RedirectResponse("/sources", status_code=303)


@router.post("/sources/{source_id}/scrape")
async def scrape_source(source_id: int, db: AsyncSession = Depends(get_db)):
    from app.models import SearchProfile
    from app.scheduler import run_scrape_for_source

    result = await db.execute(select(Source).where(Source.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        return RedirectResponse("/sources", status_code=303)

    profile_result = await db.execute(select(SearchProfile).where(SearchProfile.is_active == True))
    profile = profile_result.scalar_one_or_none()

    import asyncio
    asyncio.create_task(run_scrape_for_source(source, profile))

    return RedirectResponse("/sources?scraped=1", status_code=303)


@router.post("/scrape/run")
async def scrape_all_now():
    from app.scheduler import scrape_all
    import asyncio
    asyncio.create_task(scrape_all())
    return RedirectResponse("/?scraped=1", status_code=303)
