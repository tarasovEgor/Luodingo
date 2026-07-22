import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile
from app.models.enrollment import Enrollment
from app.schemas.user import (
    CreateProfileRequest,
    UpdateProfileRequest,
    EnrollmentRequest,
    UpdateEnrollmentRequest,
)


async def create_profile(user_id: uuid.UUID, data: CreateProfileRequest, db: AsyncSession) -> Profile:
    result = await db.execute(select(Profile).where(Profile.id == user_id))
    if result.scalar_one_or_none():
        raise ValueError("Profile already exists")

    profile = Profile(
        id=user_id,
        display_name=data.display_name,
        avatar_url=data.avatar_url,
        native_language=data.native_language,
        timezone=data.timezone,
        daily_goal_minutes=data.daily_goal_minutes,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


async def get_profile(user_id: uuid.UUID, db: AsyncSession) -> Profile:
    result = await db.execute(select(Profile).where(Profile.id == user_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        raise ValueError("Profile does not exist")
    return profile


async def update_profile(user_id: uuid.UUID, data: UpdateProfileRequest, db: AsyncSession) -> Profile:
    result = await db.execute(select(Profile).where(Profile.id == user_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        raise ValueError("Profile does not exist")

    # only update fields the client actually sent — ignore None values
    # this is what makes PATCH different from PUT
    if data.display_name is not None:
        profile.display_name = data.display_name
    if data.avatar_url is not None:
        profile.avatar_url = data.avatar_url
    if data.native_language is not None:
        profile.native_language = data.native_language
    if data.timezone is not None:
        profile.timezone = data.timezone
    if data.daily_goal_minutes is not None:
        profile.daily_goal_minutes = data.daily_goal_minutes

    await db.commit()
    await db.refresh(profile)
    return profile


async def create_enrollment(user_id: uuid.UUID, data: EnrollmentRequest, db: AsyncSession) -> Enrollment:
    # check profile exists first — can't enroll without a profile
    profile_result = await db.execute(select(Profile).where(Profile.id == user_id))
    if profile_result.scalar_one_or_none() is None:
        raise ValueError("Profile does not exist")

    # check not already enrolled in this language
    existing = await db.execute(
        select(Enrollment).where(
            Enrollment.user_id == user_id,
            Enrollment.language_code == data.language_code,
        )
    )
    if existing.scalar_one_or_none():
        raise ValueError(f"Already enrolled in {data.language_code}")

    enrollment = Enrollment(
        user_id=user_id,
        language_code=data.language_code,
        current_level=data.current_level,
    )
    db.add(enrollment)
    await db.commit()
    await db.refresh(enrollment)
    return enrollment


async def update_enrollment(
    user_id: uuid.UUID,
    language_code: str,
    data: UpdateEnrollmentRequest,
    db: AsyncSession,
) -> Enrollment:
    result = await db.execute(
        select(Enrollment).where(
            Enrollment.user_id == user_id,
            Enrollment.language_code == language_code,
        )
    )
    enrollment = result.scalar_one_or_none()
    if enrollment is None:
        raise ValueError(f"Enrollment for {language_code} not found")

    if data.current_level is not None:
        enrollment.current_level = data.current_level
    if data.is_active is not None:
        enrollment.is_active = data.is_active

    await db.commit()
    await db.refresh(enrollment)
    return enrollment


async def get_enrollments(user_id: uuid.UUID, db: AsyncSession) -> list[Enrollment]:
    result = await db.execute(
        select(Enrollment).where(Enrollment.user_id == user_id)
    )
    return list(result.scalars().all())