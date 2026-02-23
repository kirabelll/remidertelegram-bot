from pydantic import BaseModel
from datetime import date
from typing import Optional

class LicenseCreate(BaseModel):
    telegramId: int
    title: str
    description: Optional[str] = None
    expireDate: date

class LicenseResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str]
    expire_date: date
    created_at: str
    notified: bool

class UserResponse(BaseModel):
    id: int
    telegram_id: int
    username: str
    created_at: str