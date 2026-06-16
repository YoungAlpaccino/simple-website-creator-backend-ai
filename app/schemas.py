from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


# ---- Auth ----
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


# ---- Sites ----
class SiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    prompt: str = ""
    html: str = ""


class SiteUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    html: str | None = None
    prompt: str | None = None


class SiteRead(BaseModel):
    id: int
    name: str
    prompt: str
    html: str
    published: bool
    slug: str | None
    created_at: datetime
    updated_at: datetime


class SiteSummary(BaseModel):
    """Lightweight shape for list views — omits the (large) html field."""

    id: int
    name: str
    prompt: str
    published: bool
    slug: str | None
    created_at: datetime
    updated_at: datetime


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)


class PublishResponse(BaseModel):
    published: bool
    slug: str | None
    url: str | None
