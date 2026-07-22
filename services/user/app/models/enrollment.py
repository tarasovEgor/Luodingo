import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Enrollment(Base):
    __tablename__ = "user_language_enrollments"

    # table-level constraints — things that span multiple columns
    # UniqueConstraint here means one user can't enroll in the same
    # language twice — enforced at the database level, not just in Python
    __table_args__ = (
        UniqueConstraint("user_id", "language_code", name="uq_user_language"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # FK to profiles.id — if the profile is deleted, what happens to
    # enrollments? ondelete="CASCADE" means they get deleted automatically.
    # Without it, Postgres would reject deleting a profile that has
    # enrollments, which is worse.
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    # ISO 639-1 language code — "es", "fr", "ja", "nl" etc.
    # plain string, no enum, as we decided earlier
    language_code: Mapped[str] = mapped_column(String(10), nullable=False)

    # CEFR level — A1, A2, B1, B2, C1
    # also plain string, validated at the application layer not DB layer
    current_level: Mapped[str] = mapped_column(String(2), nullable=False, default="A1")

    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    # allows pausing a language without losing progress
    # when False, this enrollment is inactive but the history is preserved
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)