from datetime import datetime
from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(500))
    company: Mapped[str] = mapped_column(String(255), default="")
    location: Mapped[str] = mapped_column(String(255), default="")
    url: Mapped[str] = mapped_column(String(2000), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(50))  # linkedin / indeed / glassdoor / hackernews / custom
    description: Mapped[str] = mapped_column(Text, default="")
    posted_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_new: Mapped[bool] = mapped_column(Boolean, default=True)
    is_saved: Mapped[bool] = mapped_column(Boolean, default=False)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255))
    type: Mapped[str] = mapped_column(String(50))  # linkedin / indeed / glassdoor / hackernews / custom
    base_url: Mapped[str] = mapped_column(String(2000), default="")
    css_selectors: Mapped[str] = mapped_column(Text, default="{}")  # JSON
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    last_scraped: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class SearchProfile(Base):
    __tablename__ = "search_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255))
    keywords: Mapped[str] = mapped_column(Text, default="")  # comma-separated
    location: Mapped[str] = mapped_column(String(255), default="")
    remote_only: Mapped[bool] = mapped_column(Boolean, default=False)
    max_days_old: Mapped[int] = mapped_column(Integer, default=30)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
