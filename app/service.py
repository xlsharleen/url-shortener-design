from sqlalchemy.orm import Session
from app.utils import generate_short_code
from app.crud import create_url_mapping,short_code_exists,get_url_by_long_url

def generate_unique_short_code(db:Session)->str:
    while True:
        code = generate_short_code()
        if not short_code_exists(db,code):
            return code
        
def create_or_get_short_url(db:Session,long_url:str):
    existing_record = get_url_by_long_url(db,long_url)
    if existing_record is not None:
        return existing_record
    short_code = generate_unique_short_code(db)
    new_record = create_url_mapping(db,short_code,long_url)
    return new_record