from unittest.mock import patch

from sqlalchemy import func, select

from app.crawlers.base import BaseCrawler
from app.crawlers.hemoes.crawler import HemoesCrawler
from config.db.database import get_session
from config.db.models import BloodCenter, BloodCenterStock, BloodStockItem


@patch.object(BaseCrawler, "execute", return_value={"name": "Homes"})
def test_base_execute_is_called_once_times(mock_execute):
    crawler = HemoesCrawler()

    crawler.execute()

    assert crawler is not None
    mock_execute.assert_called_once()


@patch.object(HemoesCrawler, "send_alert")
@patch("app.crawlers.base.HttpClient.download_html")
def test_return_data_of_database(
    download_html, mock_send_alert, hemoes_fixture, monkeypatch
):
    crawler = HemoesCrawler()
    download_html.return_value.text = hemoes_fixture
    monkeypatch.setenv("WHATSAPP_URL", "https://test.whatsapp")
    monkeypatch.setenv("WHATSAPP_TOKEN", "9A8897CGS7")
    monkeypatch.setenv("WHATSAPP_NUMBER", "719899999999")

    with get_session() as session:
        BloodCenter.upsert(session, name=crawler.blood_center_name)
        session.commit()

    first_result = crawler.execute()
    second_result = crawler.execute()

    with get_session() as session:
        blood_center = session.scalar(
            select(BloodCenter).where(BloodCenter.name == crawler.blood_center_name)
        )
        blood_center_stocks = session.scalar(
            select(func.count()).select_from(BloodCenterStock)
        )
        blood_stock_items = session.scalar(
            select(func.count()).select_from(BloodStockItem)
        )

    mock_send_alert.assert_called_once_with()
    assert blood_center is not None
    assert blood_center_stocks == 1
    assert blood_stock_items == 8
    assert second_result == first_result


@patch.object(HemoesCrawler, "send_alert")
@patch("app.crawlers.base.HttpClient.download_html")
def test_return_critical_blood_types(download_html, mock_send_alert, hemoes_fixture):
    download_html.return_value.text = hemoes_fixture
    crawler = HemoesCrawler()
    with get_session() as session:
        BloodCenter.upsert(session, name=crawler.blood_center_name)
        session.commit()

    crawler.execute()
    warning_blood_types = list(crawler.filter_warning_blood_types())

    mock_send_alert.assert_called_once_with()
    assert warning_blood_types == [
        {"name": "A-", "status": "Crítico"},
        {"name": "B-", "status": "Crítico"},
        {"name": "B+", "status": "Crítico"},
        {"name": "AB-", "status": "Alerta"},
        {"name": "AB+", "status": "Alerta"},
        {"name": "O-", "status": "Alerta"},
    ]


@patch.object(HemoesCrawler, "send_alert")
@patch("app.crawlers.base.HttpClient.download_html")
def test_valid_message_data(download_html, mock_send_alert, hemoes_fixture):
    download_html.return_value.text = hemoes_fixture
    crawler = HemoesCrawler()
    with get_session() as session:
        BloodCenter.upsert(session, name=crawler.blood_center_name)
        session.commit()

    crawler.execute()
    message_notification = crawler.message_data(crawler.parsed_data)

    mock_send_alert.assert_called_once_with()
    assert "🩸 Tipo sanguíneo: B-\n  🔴 Status: Crítico\n\n" in message_notification


def test_crawler_uses_source_url_from_environment(monkeypatch):
    crawler = HemoesCrawler()
    assert crawler.URL is not None


def test_crawler_parser_is_hemoba_parser():
    crawler = HemoesCrawler()

    assert crawler._parser.__class__.__name__ == "HemoesParser"
