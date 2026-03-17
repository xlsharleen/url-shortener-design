from sqlalchemy.orm import Session
from app.models import URLMap

def create_url_mapping(db:Session,short_code:str,long_url:str):
    db_obj = URLMap(short_code=short_code, long_url=long_url,
                    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def get_url_by_code(db:Session, short_code:str):
    return db.query(URLMap).filter(URLMap.short_code == short_code).first()

def increment_click_count(db:Session, url_record:URLMap):
    url_record.click_count += 1
    db.commit()
    db.refresh(url_record)
    return url_record

def short_code_exists(db,short_code)->bool:
    return db.query(URLMap).filter(URLMap.short_code == short_code).first() is not None

def get_url_by_long_url(db:Session,long_url:str):
    return db.query(URLMap).filter(URLMap.long_url== long_url).first() 

    
