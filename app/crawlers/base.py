from abc import ABC, abstractmethod
from pathlib import Path

from jinja2 import Template

from sqlalchemy.orm import Session

from app.http.client import HttpClient
from app.services.whatsapp import Whatsapp
from config.db.database import get_session
from config.db.models import BloodCenter, BloodCenterStock

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = ROOT_DIR / "templates" / "alert.jinja2"
WARNING_STATUSES = frozenset({"crítico", "critico", "alerta"})


class BaseCrawler(ABC):
    def __init__(
        self,
        client: HttpClient | None = None,
        session: Session | None = None,
    ):
        self.client = client or HttpClient(self.URL)
        self.session = session

    def execute(self):
        raw_data = self.fetch()
        self.parsed_data = self.parse(raw_data)
        existing_snapshot = self.save_blood_data(self.parsed_data)

        if existing_snapshot:
            return self.parsed_data

        if self.filter_warning_blood_types():
            self.send_alert()

        return self.parsed_data

    def save_blood_data(self, parsed_document) -> bool:
        session = self.session or get_session()
        owns_session = self.session is None
        try:
            BloodCenter.upsert(
                session,
                name=self.blood_center_name,
                source_url=self.URL,
                donation_url=getattr(self, "blood_center_address", None),
            )
            existing_snapshot = BloodCenterStock.save_snapshot(
                session,
                self.blood_center_name,
                parsed_document["collected_at"],
                parsed_document["blood_types"],
            )
            if not existing_snapshot:
                session.commit()
            return existing_snapshot
        except Exception:
            session.rollback()
            raise
        finally:
            if owns_session:
                session.close()

    def send_alert(self) -> bool:
        """Send a WhatsApp alert when there are blood types in warning status."""
        if not self.filter_warning_blood_types():
            return False

        whatsapp_service = Whatsapp()
        notification_message = self.message_data(self.parsed_data)

        return whatsapp_service.send_notification(message=notification_message)

    def message_data(self, data: dict) -> str:
        """Render the alert notification message for warning blood types."""
        template = TEMPLATE_PATH.read_text(encoding="utf-8")

        return Template(template).render(
            {
                "blood_center_name": data["name"],
                "collected_at": data["collected_at"],
                "blood_center_address": data["address"],
                "blood_types": self.filter_warning_blood_types(),
            }
        )

    def filter_warning_blood_types(self) -> list[dict]:
        """Return only blood types whose status requires an alert."""
        return [
            blood_type
            for blood_type in self.parsed_data["blood_types"]
            if self.filter_blood_types(blood_type)
        ]

    def filter_blood_types(self, blood_type: dict) -> bool:
        return blood_type["status"].strip().lower() in WARNING_STATUSES

    @abstractmethod
    def parse(self):
        raise NotImplementedError(f"{self.__class__.__name__} must define parse()")
