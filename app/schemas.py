from pydantic import BaseModel, HttpUrl
from datetime import datetime

class URLCreate(BaseModel):
    url:HttpUrl

class URLResponse(BaseModel):
    short_code:str
    short_url:str

class URLInfoResponse(BaseModel):
    short_url:str
    long_url:str
    click_count:int
    created_at:datetime