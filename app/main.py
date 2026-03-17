from fastapi import FastAPI,Depends,HTTPException
from app.schemas import URLCreate,URLInfoResponse
from app.database import Base, engine, get_db
from app.utils import generate_short_code
from app.crud import get_url_by_code, increment_click_count
from app.models import URLMap
from app.service import create_or_get_short_url
from sqlalchemy.orm import Session
from fastapi.responses import RedirectResponse
from pydantic import BaseModel



app = FastAPI(title="URL Shortener")
Base.metadata.create_all(bind=engine)

@app.post('/shorten')
def create_short_url(data:URLCreate, db: Session = Depends(get_db)):
    url_record = create_or_get_short_url(db, str(data.url))
    short_url = f"http://localhost:8000/{url_record.short_code}"
    
    
    return{
        'short_code':url_record.short_code,
        "short_url": short_url,
        'url':data.url

    }

@app.get('/{short_code}')
def redirect_to__url(short_code:str , db:Session=Depends(get_db)):
        url_record = get_url_by_code(db, short_code)
        increment_click_count(db, url_record)
        if url_record is None:
            raise HTTPException(status_code=404,detail= 'Short URL not found')
        return RedirectResponse(url=url_record.long_url)

@app.get("/info/{short_code}",response_model=URLInfoResponse)
def get_info(short_code):
     return{}