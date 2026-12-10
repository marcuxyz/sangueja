from datetime import date, datetime
from typing import Mapping

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    select,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

STATUS_MAP = {
    "crítico": "CRITICAL",
    "critico": "CRITICAL",
    "emergência": "CRITICAL",
    "emergencia": "CRITICAL",
    "alerta": "ALERT",
    "baixo": "ALERT",
    "atenção": "ALERT",
    "atencao": "ALERT",
    "estável": "STABLE",
    "estavel": "STABLE",
    "normal": "STABLE",
    "regular": "STABLE",
    "adequado": "STABLE",
    "ótimo": "OPTIMAL",
    "otimo": "OPTIMAL",
    "bom": "OPTIMAL",
    "cheio": "OPTIMAL",
}


class Base(DeclarativeBase):
    pass


class BloodCenter(Base):
    __tablename__ = "blood_centers"
    __table_args__ = (UniqueConstraint("slug", name="uq_blood_centers_slug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    slug: Mapped[str | None] = mapped_column(String(100), nullable=True)
    uf: Mapped[str | None] = mapped_column(String(2), nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    region: Mapped[str | None] = mapped_column(String(60), nullable=True)
    parent_center_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("blood_centers.id", name="fk_blood_centers_parent"),
        nullable=True,
    )
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    donation_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    stocks: Mapped[list["BloodCenterStock"]] = relationship(
        back_populates="blood_center"
    )
    crawler_runs: Mapped[list["CrawlerRun"]] = relationship(
        back_populates="blood_center"
    )

    @classmethod
    def upsert(
        cls, session: Session, *, name: str, **attrs: str | None
    ) -> "BloodCenter":
        center = session.scalar(select(cls).where(cls.name == name))
        if center is None:
            center = cls(
                name=name,
                slug=attrs.get("slug"),
                uf=attrs.get("uf"),
                city=attrs.get("city"),
                region=attrs.get("region"),
                source_url=attrs.get("source_url"),
                donation_url=attrs.get("donation_url"),
            )
            session.add(center)
        else:
            for field in (
                "slug",
                "uf",
                "city",
                "region",
                "source_url",
                "donation_url",
            ):
                value = attrs.get(field)
                if value is not None:
                    setattr(center, field, value)

        session.flush()
        return center


class BloodType(Base):
    __tablename__ = "blood_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    stock_items: Mapped[list["BloodStockItem"]] = relationship(
        back_populates="blood_type"
    )


class BloodCenterStock(Base):
    __tablename__ = "blood_center_stocks"
    __table_args__ = (
        UniqueConstraint(
            "blood_center_id",
            "collected_at",
            name="uq_blood_center_stocks_center_date",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    blood_center_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("blood_centers.id", name="fk_blood_center"),
        nullable=False,
    )
    collected_at: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    blood_center: Mapped["BloodCenter"] = relationship(back_populates="stocks")
    items: Mapped[list["BloodStockItem"]] = relationship(
        back_populates="stock",
        cascade="all, delete-orphan",
    )

    @staticmethod
    def normalize_collected_at(collected_at: str) -> date:
        for parser in (
            datetime.fromisoformat,
            lambda value: datetime.strptime(value, "%d/%m/%Y"),
            lambda value: datetime.strptime(value, "%d/%m/%y"),
        ):
            try:
                return parser(collected_at).date()
            except ValueError:
                continue

        raise ValueError(f"Invalid collection date: {collected_at}")

    @classmethod
    def save_snapshot(
        cls,
        session: Session,
        blood_center_name: str,
        collected_at: str,
        bloods: list[Mapping[str, str]],
    ) -> bool:
        collected_date = cls.normalize_collected_at(collected_at)
        center = session.scalar(
            select(BloodCenter).where(BloodCenter.name == blood_center_name)
        )
        if center is None:
            raise ValueError(f"Blood center not found: {blood_center_name}")

        existing_stock = session.scalar(
            select(cls).where(
                cls.blood_center_id == center.id,
                cls.collected_at == collected_date,
            )
        )
        if existing_stock is not None:
            return True

        blood_type_names = {blood["name"] for blood in bloods}
        blood_types_by_name = {
            bt.name: bt
            for bt in session.scalars(
                select(BloodType).where(BloodType.name.in_(blood_type_names))
            )
        }

        stock = cls(
            blood_center_id=center.id,
            collected_at=collected_date,
        )
        for blood in bloods:
            blood_type = blood_types_by_name.get(blood["name"])
            if blood_type is None:
                raise ValueError(f"Blood type not found: {blood['name']}")

            stock.items.append(
                BloodStockItem(
                    blood_type_id=blood_type.id,
                    status=blood["status"],
                    normalized_status=BloodStockItem.normalize_status(blood["status"]),
                )
            )

        session.add(stock)
        session.flush()
        return False


class BloodStockItem(Base):
    __tablename__ = "blood_stock_items"
    __table_args__ = (
        UniqueConstraint(
            "blood_center_stock_id",
            "blood_type_id",
            name="unique_stock_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    blood_center_stock_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("blood_center_stocks.id", name="fk_blood_center_stock"),
        nullable=False,
    )
    blood_type_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("blood_types.id", name="fk_blood_type"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String, nullable=False)
    normalized_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    stock: Mapped["BloodCenterStock"] = relationship(back_populates="items")
    blood_type: Mapped["BloodType"] = relationship(back_populates="stock_items")

    @staticmethod
    def normalize_status(raw_status: str) -> str:
        return STATUS_MAP.get(raw_status.strip().lower(), "UNKNOWN")


class CrawlerRun(Base):
    __tablename__ = "crawler_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    blood_center_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("blood_centers.id", name="fk_crawler_runs_blood_center"),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    blood_center: Mapped["BloodCenter"] = relationship(back_populates="crawler_runs")
