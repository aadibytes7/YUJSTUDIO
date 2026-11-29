"""Workspace- and tenant-scoped base repository utilities and FK ownership guards."""
from __future__ import annotations

from typing import TypeVar

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.entities import Brand

T = TypeVar("T")


def _scope_filter(model: type[T], user_id: str, workspace_id: str | None = None):
    if workspace_id and hasattr(model, "workspace_id"):
        return or_(model.workspace_id == workspace_id, (model.user_id == user_id) & (model.workspace_id.is_(None)))
    return model.user_id == user_id


def get_owned(
    db: Session,
    model: type[T],
    record_id: str,
    user_id: str,
    *,
    workspace_id: str | None = None,
) -> T | None:
    """Retrieves a record scoped strictly to active workspace (or personal legacy user_id)."""
    return (
        db.query(model)
        .filter(model.id == record_id, _scope_filter(model, user_id, workspace_id))
        .first()
    )


def list_owned(
    db: Session,
    model: type[T],
    user_id: str,
    *,
    workspace_id: str | None = None,
    allowed_brand_ids: tuple[str, ...] | None = None,
    brand_access_mode: str = "all",
    limit: int = 200,
) -> list[T]:
    q = db.query(model).filter(_scope_filter(model, user_id, workspace_id))
    if brand_access_mode == "restricted":
        brand_list = list(allowed_brand_ids or ())
        if model is Brand:
            if not brand_list:
                return []
            q = q.filter(Brand.id.in_(brand_list))
        elif hasattr(model, "brand_id"):
            if not brand_list:
                return []
            q = q.filter(model.brand_id.in_(brand_list))
    if hasattr(model, "created_at"):
        q = q.order_by(model.created_at.desc())
    return q.limit(limit).all()


def assert_owned_fk(
    db: Session,
    model: type[T],
    record_id: str | None,
    user_id: str,
    label: str = "Resource",
    *,
    workspace_id: str | None = None,
) -> str | None:
    """Verifies that an optional foreign key belongs strictly to caller's workspace or user_id."""
    if not record_id:
        return None
    obj = get_owned(db, model, record_id, user_id, workspace_id=workspace_id)
    if not obj:
        raise HTTPException(404, f"{label} not found")
    return obj.id


def resolve_owned_brand_id(
    db: Session,
    user_id: str,
    brand_id_or_slug: str | None,
    *,
    workspace_id: str | None = None,
    create_slug_if_missing: bool = False,
) -> str | None:
    """Resolves a brand ID or slug scoped strictly to workspace/user_id, rejecting foreign tenant brand IDs."""
    if not brand_id_or_slug:
        return None
    val = brand_id_or_slug.strip()
    if not val:
        return None

    scope = _scope_filter(Brand, user_id, workspace_id)
    by_id = db.query(Brand).filter(Brand.id == val, scope).first()
    if by_id:
        return by_id.id

    # If the caller supplied a brd_* ID owned by another tenant/workspace, reject explicitly with 404
    if val.startswith("brd_"):
        raise HTTPException(404, "Brand not found")

    by_slug = db.query(Brand).filter(Brand.slug == val.lower(), scope).first()
    if by_slug:
        return by_slug.id

    if create_slug_if_missing:
        brand = Brand(
            user_id=user_id,
            workspace_id=workspace_id,
            slug=val.lower()[:80],
            name=val.replace("-", " ").title()[:120],
            approval_required=True,
        )
        db.add(brand)
        db.flush()
        return brand.id

    return None
