from unittest.mock import patch

from sqlalchemy import func, select

from app.crawlers.base import BaseCrawler
from app.crawlers.hemoba.crawler import HemobaCrawler
from config.db.database import get_session
from config.db.models import BloodCenter, BloodCenterStock, BloodStockItem


@patch.object(BaseCrawler, "execute", return_value={"name": "Hemoba"})
def test_base_execute_is_called_once_times(mock_execute):
    crawler = HemobaCrawler()
    crawler.execute()

    assert crawler is not None
    mock_execute.assert_called_once()


@patch.object(HemobaCrawler, "send_alert")
@patch("app.crawlers.base.HttpClient.download_html")
def test_return_data_of_database(
    download_html, mock_send_alert, hemoba_html, monkeypatch
):
    download_html.return_value.text = hemoba_html
    monkeypatch.setenv("WHATSAPP_URL", "https://test.whatsapp")
    monkeypatch.setenv("WHATSAPP_TOKEN", "9A8897CGS7")
    monkeypatch.setenv("WHATSAPP_NUMBER", "719899999999")

    crawler = HemobaCrawler()
    with get_session() as session:
        BloodCenter.upsert(session, name="Hemoba")
        session.commit()

    first_result = crawler.execute()
    second_result = crawler.execute()

    with get_session() as session:
        blood_center = session.scalar(
            select(BloodCenter).where(BloodCenter.name == "Hemoba")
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


@patch.object(HemobaCrawler, "send_alert")
@patch("app.crawlers.base.HttpClient.download_html")
def test_return_critical_blood_types(download_html, mock_send_alert, hemoba_html):
    download_html.return_value.text = hemoba_html
    crawler = HemobaCrawler()
    crawler.execute()
    warning_blood_types = list(crawler.filter_warning_blood_types())

    mock_send_alert.assert_called_once_with()
    assert warning_blood_types == [
        {"name": "A+", "status": "Alerta"},
        {"name": "A-", "status": "Alerta"},
        {"name": "B+", "status": "Alerta"},
        {"name": "B-", "status": "Crítico"},
        {"name": "O+", "status": "Crítico"},
        {"name": "O-", "status": "Crítico"},
    ]


@patch.object(HemobaCrawler, "send_alert")
@patch("app.crawlers.base.HttpClient.download_html")
def test_valid_message_data(download_html, mock_send_alert, hemoba_html):
    download_html.return_value.text = hemoba_html
    crawler = HemobaCrawler()

    crawler.execute()
    message_notification = crawler.message_data(crawler.parsed_data)

    mock_send_alert.assert_called_once_with()
    assert "🩸 Tipo sanguíneo: A+\n  🟡 Status: Alerta\n\n" in message_notification


def test_crawler_uses_source_url_from_environment():
    crawler = HemobaCrawler()

    assert crawler.URL == "http://www.hemoba.ba.gov.br/"


def test_crawler_parser_is_hemoba_parser():
    crawler = HemobaCrawler()

    assert crawler._parser.__class__.__name__ == "Parser"
