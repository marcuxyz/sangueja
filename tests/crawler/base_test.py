from unittest.mock import MagicMock, patch

from app.crawlers.base import BaseCrawler


class DummyCrawler(BaseCrawler):
    URL = "https://example.org"

    def __init__(self, parsed_data: dict, existing_snapshot: bool = False):
        self.blood_center_name = "DummyCenter"
        self.blood_center_address = "https://example.org/doar"
        self._dummy_parsed_data = parsed_data
        self._existing_snapshot = existing_snapshot
        super().__init__(client=MagicMock(), session=MagicMock())

    def fetch(self) -> str:
        return ""

    def parse(self, raw_data: str) -> dict:
        return self._dummy_parsed_data

    def save_blood_data(self, parsed_document) -> bool:
        return self._existing_snapshot


@patch("app.crawlers.base.Whatsapp")
def test_execute_does_not_send_alert_when_all_blood_types_are_stable(mock_whatsapp):
    parsed_data = {
        "name": "DummyCenter",
        "address": "https://example.org/doar",
        "collected_at": "2026-12-10",
        "blood_types": [
            {"name": "A+", "status": "Estável"},
            {"name": "O-", "status": "Estável"},
        ],
    }
    crawler = DummyCrawler(parsed_data=parsed_data)

    result = crawler.execute()

    assert result == parsed_data
    mock_whatsapp.assert_not_called()


@patch("app.crawlers.base.Whatsapp")
def test_send_alert_returns_false_when_no_warning_blood_types(mock_whatsapp):
    crawler = DummyCrawler(
        parsed_data={
            "name": "DummyCenter",
            "address": "https://example.org/doar",
            "collected_at": "2026-12-10",
            "blood_types": [{"name": "O+", "status": "Estável"}],
        }
    )
    crawler.parsed_data = crawler._dummy_parsed_data

    assert crawler.send_alert() is False
    mock_whatsapp.assert_not_called()


@patch("app.crawlers.base.Whatsapp")
def test_execute_sends_alert_when_warning_blood_types_exist(mock_whatsapp):
    mock_whatsapp.return_value.send_notification.return_value = True
    parsed_data = {
        "name": "DummyCenter",
        "address": "https://example.org/doar",
        "collected_at": "2026-12-10",
        "blood_types": [
            {"name": "O-", "status": " Crítico "},
            {"name": "A-", "status": "ALERTA"},
            {"name": "B+", "status": "Estável"},
        ],
    }
    crawler = DummyCrawler(parsed_data=parsed_data)

    crawler.execute()

    mock_whatsapp.assert_called_once_with()
    mock_whatsapp.return_value.send_notification.assert_called_once()
    sent_message = mock_whatsapp.return_value.send_notification.call_args.kwargs[
        "message"
    ]
    assert "O-" in sent_message
    assert "A-" in sent_message
    assert "B+" not in sent_message


@patch("app.crawlers.base.Whatsapp")
def test_execute_does_not_send_alert_when_snapshot_already_exists(mock_whatsapp):
    parsed_data = {
        "name": "DummyCenter",
        "address": "https://example.org/doar",
        "collected_at": "2026-12-10",
        "blood_types": [{"name": "O-", "status": "Crítico"}],
    }
    crawler = DummyCrawler(parsed_data=parsed_data, existing_snapshot=True)

    crawler.execute()

    mock_whatsapp.assert_not_called()
