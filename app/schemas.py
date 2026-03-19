from datetime import datetime
from pydantic import BaseModel, HttpUrl


class URLCreate(BaseModel):
    url: HttpUrl
    expires_at: datetime | None = None


class URLResponse(BaseModel):
    short_code: str
    short_url: str
    url: HttpUrl


class URLInfoResponse(BaseModel):
    short_url: str
    long_url: str
    click_count: int
    created_at: datetime
    expires_at: datetime | None