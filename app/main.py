import time
import threading
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.schemas import URLCreate, URLInfoResponse
from app.database import Base, engine, get_db, SessionLocal
from app.crud import get_url_by_id, increment_click_count_by
from app.service import create_or_get_short_url
from app.utils import encode_base62, decode_base62
from app.cache import (
    incr_click,
    get_cached_value,
    set_long_url_to_cache,
    set_null_to_cache,
    try_acquire_lock,
    release_lock,
    delete_long_url_from_cache,
    get_all_click_keys,
    get_click_count,
    get_and_delete_click_count_by_key,
    extract_short_code_from_click_key,
    NULL_CACHE_VALUE,
)

app = FastAPI(title="URL Shortener")
Base.metadata.create_all(bind=engine)

FLUSH_INTERVAL_SECONDS = 5


def is_expired(expires_at) -> bool:
    if expires_at is None:
        return False
    now = datetime.utcnow()
    return now > expires_at


def resolve_url_record_with_cache_and_lock(db: Session, short_code: str):
    cached_value = get_cached_value(short_code)

    try:
        url_id = decode_base62(short_code)
    except ValueError:
        set_null_to_cache(short_code)
        raise HTTPException(status_code=404, detail="Invalid short code")

    if cached_value is not None:
        if cached_value == NULL_CACHE_VALUE:
            raise HTTPException(status_code=404, detail="Short URL not found")

        url_record = get_url_by_id(db, url_id)
        if url_record is None:
            set_null_to_cache(short_code)
            raise HTTPException(status_code=404, detail="Short URL not found")

        if is_expired(url_record.expires_at):
            delete_long_url_from_cache(short_code)
            raise HTTPException(status_code=410, detail="Short URL expired")

        return url_record, cached_value

    got_lock = try_acquire_lock(short_code)

    if got_lock:
        try:
            cached_value = get_cached_value(short_code)
            if cached_value is not None:
                if cached_value == NULL_CACHE_VALUE:
                    raise HTTPException(status_code=404, detail="Short URL not found")

                url_record = get_url_by_id(db, url_id)
                if url_record is None:
                    set_null_to_cache(short_code)
                    raise HTTPException(status_code=404, detail="Short URL not found")

                if is_expired(url_record.expires_at):
                    delete_long_url_from_cache(short_code)
                    raise HTTPException(status_code=410, detail="Short URL expired")

                return url_record, cached_value

            url_record = get_url_by_id(db, url_id)
            if url_record is None:
                set_null_to_cache(short_code)
                raise HTTPException(status_code=404, detail="Short URL not found")

            if is_expired(url_record.expires_at):
                raise HTTPException(status_code=410, detail="Short URL expired")

            set_long_url_to_cache(short_code, url_record.long_url)
            return url_record, url_record.long_url
        finally:
            release_lock(short_code)

    for _ in range(5):
        time.sleep(0.05)
        cached_value = get_cached_value(short_code)
        if cached_value is not None:
            if cached_value == NULL_CACHE_VALUE:
                raise HTTPException(status_code=404, detail="Short URL not found")

            url_record = get_url_by_id(db, url_id)
            if url_record is None:
                set_null_to_cache(short_code)
                raise HTTPException(status_code=404, detail="Short URL not found")

            if is_expired(url_record.expires_at):
                delete_long_url_from_cache(short_code)
                raise HTTPException(status_code=410, detail="Short URL expired")

            return url_record, cached_value

    url_record = get_url_by_id(db, url_id)
    if url_record is None:
        set_null_to_cache(short_code)
        raise HTTPException(status_code=404, detail="Short URL not found")

    if is_expired(url_record.expires_at):
        raise HTTPException(status_code=410, detail="Short URL expired")

    set_long_url_to_cache(short_code, url_record.long_url)
    return url_record, url_record.long_url


# def flush_click_counts():
#     while True:
#         time.sleep(FLUSH_INTERVAL_SECONDS)
#         db = SessionLocal()
#         try:
#             click_keys = get_all_click_keys()
#             for key in click_keys:
#                 delta = get_and_delete_click_count_by_key(key)
#                 if delta <= 0:
#                     continue

#                 short_code = extract_short_code_from_click_key(key)

#                 try:
#                     url_id = decode_base62(short_code)
#                 except ValueError:
#                     continue

#                 increment_click_count_by(db, url_id, delta)
#         except Exception as e:
#             print(f"[flush_click_counts] error: {e}")
#         finally:
#             db.close()

def flush_click_counts():
    while True:
        time.sleep(FLUSH_INTERVAL_SECONDS)
        db = SessionLocal()
        try:
            click_keys = get_all_click_keys()
            has_update = False

            for key in click_keys:
                delta = get_and_delete_click_count_by_key(key)
                if delta <= 0:
                    continue

                short_code = extract_short_code_from_click_key(key)

                try:
                    url_id = decode_base62(short_code)
                except ValueError:
                    continue

                increment_click_count_by(db, url_id, delta)
                has_update = True

            if has_update:
                db.commit()

        except Exception as e:
            db.rollback()
            print(f"[flush_click_counts] error: {e}")
        finally:
            db.close()


@app.on_event("startup")
def start_background_worker():
    thread = threading.Thread(target=flush_click_counts, daemon=True)
    thread.start()


@app.post("/shorten")
def create_short_url(data: URLCreate, db: Session = Depends(get_db)):
    url_record = create_or_get_short_url(
        db,
        str(data.url),
        data.expires_at,
    )
    short_code = encode_base62(url_record.id)
    short_url = f"http://localhost:8000/{short_code}"

    if not is_expired(url_record.expires_at):
        set_long_url_to_cache(short_code, url_record.long_url)

    return {
        "short_code": short_code,
        "short_url": short_url,
        "url": str(data.url),
    }


@app.get("/{short_code}")
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    url_record, long_url = resolve_url_record_with_cache_and_lock(db, short_code)
    incr_click(short_code)
    return RedirectResponse(url=long_url)


@app.get("/info/{short_code}", response_model=URLInfoResponse)
def get_info(short_code: str, db: Session = Depends(get_db)):
    try:
        url_id = decode_base62(short_code)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid short code")

    url_record = get_url_by_id(db, url_id)
    if url_record is None:
        raise HTTPException(status_code=404, detail="Short URL not found")

    short_url = f"http://localhost:8000/{short_code}"
    pending_clicks = get_click_count(short_code)

    return {
        "short_url": short_url,
        "long_url": url_record.long_url,
        "click_count": url_record.click_count + pending_clicks,
        "created_at": url_record.created_at,
        "expires_at": url_record.expires_at,
    }