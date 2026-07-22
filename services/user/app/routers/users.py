import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user_id
from app.services import user_service
from app.schemas.user import (
    CreateProfileRequest,
    UpdateProfileRequest,
    ProfileResponse,
    EnrollmentRequest,
    EnrollmentResponse,
    UpdateEnrollmentRequest,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/profile", response_model=ProfileResponse, status_code=201)
async def create_profile(
    data: CreateProfileRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await user_service.create_profile(user_id, data, db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await user_service.get_profile(user_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/profile", response_model=ProfileResponse)
async def update_profile(
    data: UpdateProfileRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await user_service.update_profile(user_id, data, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{user_id}", response_model=ProfileResponse)
async def get_public_profile(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    # public route — no auth required, user_id comes from the URL path
    try:
        return await user_service.get_profile(user_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/enroll", response_model=EnrollmentResponse, status_code=201)
async def create_enrollment(
    data: EnrollmentRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await user_service.create_enrollment(user_id, data, db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/enrollments", response_model=list[EnrollmentResponse])
async def get_enrollments(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await user_service.get_enrollments(user_id, db)


@router.patch("/enrollments/{language_code}", response_model=EnrollmentResponse)
async def update_enrollment(
    language_code: str,
    data: UpdateEnrollmentRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await user_service.update_enrollment(user_id, language_code, data, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))