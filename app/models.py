from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String
from app.database import Base


class URLMap(Base):
    __tablename__ = "url_map"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    long_url = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    click_count = Column(Integer, default=0, nullable=False)