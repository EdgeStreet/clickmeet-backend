from pydantic import BaseModel, EmailStr
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True         # Login token validation schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None
    # Meeting Validation Schemas
class MeetingCreate(BaseModel):
    meeting_id: str

class MeetingResponse(BaseModel):
    id: int
    meeting_id: str
    host_id: int
    created_at: datetime

    class Config:
        from_attributes = True