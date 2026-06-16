import re
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..database import get_session
from ..deps import get_current_user
from ..models import Site, User
from ..schemas import (
    PublishResponse,
    SiteCreate,
    SiteRead,
    SiteSummary,
    SiteUpdate,
)

router = APIRouter(prefix="/api/sites", tags=["sites"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return base or "site"


def _unique_slug(session: Session, name: str) -> str:
    base = _slugify(name)
    # Append a short random suffix to guarantee global uniqueness.
    for _ in range(5):
        candidate = f"{base}-{secrets.token_hex(3)}"
        if not session.exec(select(Site).where(Site.slug == candidate)).first():
            return candidate
    return f"{base}-{secrets.token_hex(6)}"


def _get_owned_site(site_id: int, user: User, session: Session) -> Site:
    site = session.get(Site, site_id)
    if not site or site.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")
    return site


@router.get("", response_model=list[SiteSummary])
def list_sites(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
) -> list[Site]:
    return session.exec(
        select(Site).where(Site.owner_id == user.id).order_by(Site.updated_at.desc())
    ).all()


@router.post("", response_model=SiteRead, status_code=status.HTTP_201_CREATED)
def create_site(
    data: SiteCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Site:
    site = Site(owner_id=user.id, name=data.name, prompt=data.prompt, html=data.html)
    session.add(site)
    session.commit()
    session.refresh(site)
    return site


@router.get("/{site_id}", response_model=SiteRead)
def get_site(
    site_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Site:
    return _get_owned_site(site_id, user, session)


@router.put("/{site_id}", response_model=SiteRead)
def update_site(
    site_id: int,
    data: SiteUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Site:
    site = _get_owned_site(site_id, user, session)
    updates = data.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(site, key, value)
    site.updated_at = datetime.now(timezone.utc)
    session.add(site)
    session.commit()
    session.refresh(site)
    return site


@router.delete("/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_site(
    site_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    site = _get_owned_site(site_id, user, session)
    session.delete(site)
    session.commit()


@router.post("/{site_id}/publish", response_model=PublishResponse)
def publish_site(
    site_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PublishResponse:
    site = _get_owned_site(site_id, user, session)
    if not site.html.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Generate or add content before publishing.",
        )
    if not site.slug:
        site.slug = _unique_slug(session, site.name)
    site.published = True
    site.updated_at = datetime.now(timezone.utc)
    session.add(site)
    session.commit()
    session.refresh(site)
    return PublishResponse(
        published=True, slug=site.slug, url=f"/p/{site.slug}"
    )


@router.post("/{site_id}/unpublish", response_model=PublishResponse)
def unpublish_site(
    site_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PublishResponse:
    site = _get_owned_site(site_id, user, session)
    site.published = False
    site.updated_at = datetime.now(timezone.utc)
    session.add(site)
    session.commit()
    return PublishResponse(published=False, slug=site.slug, url=None)
