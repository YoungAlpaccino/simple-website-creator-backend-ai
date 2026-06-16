from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from ..database import get_session
from ..models import Site

router = APIRouter(tags=["public"])


@router.get("/p/{slug}", response_class=HTMLResponse)
def view_published_site(slug: str, session: Session = Depends(get_session)) -> HTMLResponse:
    """Serve a published site's raw HTML at a public URL — no auth required."""
    site = session.exec(
        select(Site).where(Site.slug == slug, Site.published == True)  # noqa: E712
    ).first()
    if not site:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Published site not found"
        )
    return HTMLResponse(content=site.html)
