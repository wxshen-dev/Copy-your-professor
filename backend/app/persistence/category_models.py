"""Category catalog, current assignments and the review journal."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.database import Base


class Category(Base):
    __tablename__ = "course_category"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("course.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(80))
    definition: Mapped[str] = mapped_column(String(400))
    family: Mapped[str | None] = mapped_column(String(16))
    page_assets: Mapped[bool] = mapped_column(server_default=text("false"))
    origin: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        UniqueConstraint("course_id", "id"),
        Index("uq_category_name", course_id, func.lower(name), unique=True),
    )


class MaterialCategory(Base):
    __tablename__ = "material_category"
    course_id: Mapped[int] = mapped_column(ForeignKey("course.id", ondelete="CASCADE"), primary_key=True)
    source_key: Mapped[str] = mapped_column(String(32), primary_key=True)
    category_id: Mapped[int | None]
    family_only: Mapped[str | None] = mapped_column(String(16))
    locked: Mapped[bool] = mapped_column(server_default=text("false"))
    origin: Mapped[str] = mapped_column(String(10))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        ForeignKeyConstraint(
            ["course_id", "category_id"], ["course_category.course_id", "course_category.id"]
        ),
        Index("ix_material_category_browse", "course_id", "category_id"),
    )


class Suggestion(Base):
    __tablename__ = "classification_suggestion"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("course.id", ondelete="CASCADE"))
    source_key: Mapped[str] = mapped_column(String(32))
    fingerprint: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(240))
    previous_id: Mapped[int | None]
    previous_family: Mapped[str | None] = mapped_column(String(16))
    previous_origin: Mapped[str | None] = mapped_column(String(10))
    previous_lock: Mapped[bool] = mapped_column(server_default=text("false"))
    category_id: Mapped[int | None]
    proposed_name: Mapped[str | None] = mapped_column(String(80))
    proposed_family: Mapped[str | None] = mapped_column(String(16))
    definition: Mapped[str | None] = mapped_column(String(400))
    reason: Mapped[str] = mapped_column(String(320))
    provider: Mapped[str] = mapped_column(String(24))
    model: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(32))
    state: Mapped[str] = mapped_column(String(15))
    batch: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        ForeignKeyConstraint(
            ["course_id", "category_id"], ["course_category.course_id", "course_category.id"]
        ),
        ForeignKeyConstraint(
            ["course_id", "previous_id"], ["course_category.course_id", "course_category.id"]
        ),
        Index("ix_classification_source", course_id, source_key, id.desc()),
        Index("ix_classification_review", course_id, state, id.desc()),
        Index(
            "uq_classification_pending",
            course_id,
            source_key,
            unique=True,
            postgresql_where=text("state='pending'"),
        ),
    )
