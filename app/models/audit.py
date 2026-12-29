
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String

from app.db.database import Base


class DocumentAccessAudit(Base):
    __tablename__ = "document_access_audit"

    id = Column(
    Integer,
    primary_key=True,
)

    action = Column(
        String(20),
        nullable=False,
    )

    actor_username = Column(
        String(100),
        nullable=False,
        index=True,
    )

    document_id = Column(
        Integer,
        nullable=False,
        index=True,
    )

    document_name = Column(
        String(255),
        nullable=False,
    )

    role_name = Column(
        String(100),
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
