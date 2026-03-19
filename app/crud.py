from datetime import datetime
from sqlalchemy.orm import Session
from app.models import URLMap


def create_url_mapping(
    db: Session,
    long_url: str,
    expires_at: datetime | None = None
) -> URLMap:
    db_obj = URLMap(
        long_url=long_url,
        expires_at=expires_at,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def get_url_by_id(db: Session, url_id: int) -> URLMap | None:
    return db.query(URLMap).filter(URLMap.id == url_id).first()


def get_url_by_long_url(db: Session, long_url: str) -> URLMap | None:
    return db.query(URLMap).filter(URLMap.long_url == long_url).first()


def increment_click_count(db: Session, url_record: URLMap) -> URLMap:
    url_record.click_count += 1
    db.commit()
    db.refresh(url_record)
    return url_record


def increment_click_count_by(db: Session, url_id: int, delta: int) -> None:
    db.query(URLMap).filter(URLMap.id == url_id).update({
        URLMap.click_count: URLMap.click_count + delta
    })