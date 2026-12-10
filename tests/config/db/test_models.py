from datetime import date

import pytest
from sqlalchemy import select

from config.db.database import get_session
from config.db.models import BloodCenter, BloodCenterStock, BloodStockItem


@pytest.mark.parametrize(
    ("collected_at", "expected"),
    (
        ("2026-07-27T09:35:31-03:00", date(2026, 7, 27)),
        ("05/08/2026", date(2026, 8, 5)),
        ("12/04/21", date(2021, 4, 12)),
    ),
)
def test_normalize_collected_at(collected_at, expected):
    assert BloodCenterStock.normalize_collected_at(collected_at) == expected


def test_normalize_collected_at_rejects_invalid_date():
    with pytest.raises(ValueError, match="Invalid collection date"):
        BloodCenterStock.normalize_collected_at("not-a-date")


@pytest.mark.parametrize(
    ("raw_status", "expected"),
    (
        ("Crítico", "CRITICAL"),
        ("critico ", "CRITICAL"),
        ("Alerta", "ALERT"),
        ("Baixo", "ALERT"),
        ("Estável", "STABLE"),
        ("Adequado", "STABLE"),
        ("Ótimo", "OPTIMAL"),
        ("Desconhecido", "UNKNOWN"),
    ),
)
def test_normalize_status(raw_status, expected):
    assert BloodStockItem.normalize_status(raw_status) == expected


def test_upsert_blood_center_and_save_snapshot_normalized_status():
    with get_session() as session:
        center = BloodCenter.upsert(
            session,
            name="Hemominas",
            slug="hemominas",
            uf="MG",
            city="Belo Horizonte",
            region="Sudeste",
            source_url="https://www.hemominas.mg.gov.br/",
            donation_url="https://www.hemominas.mg.gov.br/doacao",
        )
        session.commit()
        center_id = center.id

        is_existing = BloodCenterStock.save_snapshot(
            session,
            "Hemominas",
            "2026-12-10",
            [{"name": "O-", "status": "Crítico"}, {"name": "A+", "status": "Estável"}],
        )
        session.commit()
        assert is_existing is False

    with get_session() as session:
        loaded_center = session.scalar(
            select(BloodCenter).where(BloodCenter.id == center_id)
        )
        items = session.scalars(select(BloodStockItem).order_by(BloodStockItem.id)).all()

    assert loaded_center is not None
    assert (loaded_center.slug, loaded_center.uf, loaded_center.city) == (
        "hemominas",
        "MG",
        "Belo Horizonte",
    )
    assert [(item.status, item.normalized_status) for item in items] == [
        ("Crítico", "CRITICAL"),
        ("Estável", "STABLE"),
    ]
