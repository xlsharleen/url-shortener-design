from datetime import datetime
from sqlalchemy.orm import Session
from app.crud import create_url_mapping, get_url_by_long_url


def create_or_get_short_url(db: Session, long_url: str, expires_at: datetime | None = None):
    existing_record = get_url_by_long_url(db, long_url)
    if existing_record is not None:
        return existing_record

    new_record = create_url_mapping(db, long_url, expires_at)
    return new_record