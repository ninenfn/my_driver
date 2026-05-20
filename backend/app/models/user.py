import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, Enum as SQLEnum, func
from app.database import GUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class UserRole(str, enum.Enum):
    CLIENT = "client"
    DRIVER = "driver"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, name="user_role"), nullable=False, default=UserRole.CLIENT
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Все отношения с явным указанием foreign_keys
    client_profile: Mapped["ClientProfile | None"] = relationship(
        "ClientProfile", back_populates="user", uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="[ClientProfile.user_id]"
    )
    driver_profile: Mapped["DriverProfile | None"] = relationship(
        "DriverProfile", back_populates="user", uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="[DriverProfile.user_id]"
    )
    orders_as_client: Mapped[list["Order"]] = relationship(
        "Order", back_populates="client",
        foreign_keys="[Order.client_id]"
    )
    orders_as_driver: Mapped[list["Order"]] = relationship(
        "Order", back_populates="driver",
        foreign_keys="[Order.driver_id]"
    )
    sent_messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="sender",
        foreign_keys="[Message.sender_id]"
    )
    reviews_given: Mapped[list["Review"]] = relationship(
        "Review", back_populates="reviewer",
        foreign_keys="[Review.reviewer_id]"
    )
    reviews_received: Mapped[list["Review"]] = relationship(
        "Review", back_populates="target_user",
        foreign_keys="[Review.target_user_id]"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="[Notification.user_id]"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"