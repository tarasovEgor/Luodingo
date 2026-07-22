import uuid
from typing import Optional
from datetime import datetime

from pydantic import BaseModel


class CreateProfileRequest(BaseModel):
    display_name: str
    avatar_url: Optional[str] = None
    native_language: str
    daily_goal_minutes: Optional[int] = None
    timezone: Optional[str] = None


class UpdateProfileRequest(BaseModel):
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    native_language: Optional[str] = None
    daily_goal_minutes: Optional[int] = None
    timezone: Optional[str] = None


class ProfileResponse(BaseModel):
    id: uuid.UUID
    display_name: str
    avatar_url: Optional[str] = None
    native_language: str
    timezone: Optional[str] = None
    daily_goal_minutes: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EnrollmentRequest(BaseModel):
    language_code: str
    current_level: str = "A1"  # default matches the model default


class EnrollmentResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    language_code: str
    current_level: str
    enrolled_at: datetime
    is_active: bool

    model_config = {"from_attributes": True}


class UpdateEnrollmentRequest(BaseModel):
    current_level: Optional[str] = None
    is_active: Optional[bool] = None