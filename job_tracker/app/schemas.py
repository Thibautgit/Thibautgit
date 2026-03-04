from datetime import datetime
from pydantic import BaseModel


class JobOut(BaseModel):
    id: int
    title: str
    company: str
    location: str
    url: str
    source: str
    description: str
    posted_date: datetime | None
    is_new: bool
    is_saved: bool
    is_dismissed: bool
    scraped_at: datetime

    model_config = {"from_attributes": True}


class SourceCreate(BaseModel):
    name: str
    type: str
    base_url: str = ""
    css_selectors: str = "{}"
    is_active: bool = False


class SourceOut(BaseModel):
    id: int
    name: str
    type: str
    base_url: str
    css_selectors: str
    is_active: bool
    last_scraped: datetime | None

    model_config = {"from_attributes": True}


class SearchProfileCreate(BaseModel):
    name: str
    keywords: str = ""
    location: str = ""
    remote_only: bool = False
    max_days_old: int = 30
    is_active: bool = False


class SearchProfileOut(BaseModel):
    id: int
    name: str
    keywords: str
    location: str
    remote_only: bool
    max_days_old: int
    is_active: bool

    model_config = {"from_attributes": True}
