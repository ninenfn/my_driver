import uuid
from datetime import datetime
from sqlalchemy import Float, Integer, Text, DateTime, ForeignKey, func
from app.database import GUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Route(Base):
    __tablename__ = "routes"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    order_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    polyline: Mapped[str | None] = mapped_column(Text, nullable=True)  
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


    order: Mapped["Order"] = relationship("Order", back_populates="route")

    def __repr__(self) -> str:
        return f"<Route(id={self.id}, distance={self.distance_km}km, duration={self.estimated_duration_min}min)>"