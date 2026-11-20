from datetime import datetime, timezone

from sqlalchemy.orm import Mapped, mapped_column

from database import Base


def utc_now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(timezone.utc)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str]
    severity: Mapped[str]
    source: Mapped[str]
    metric_name: Mapped[str]
    metric_value: Mapped[float]
    threshold: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
