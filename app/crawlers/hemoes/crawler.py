import os

from app.crawlers.base import BaseCrawler
from app.crawlers.hemoes.parser import HemoesParser


class HemoesCrawler(BaseCrawler):
    URL = os.getenv(
        "HEMOES_URL",
        "https://dados.es.gov.br/api/action/datastore_search?resource_id=d73f9335-f454-4d1a-bfba-51ed2dac9cb6&limit=1&sort=_id+desc",
    )

    def __init__(self):
        super().__init__()

        self.blood_center_name = "Hemoes"
        self.blood_center_address = "https://hemoes.es.gov.br/enderecos-dos-hemocentros"
        self._parser = HemoesParser()

    def fetch(self) -> str:
        response = self.client.download_html()
        return response.text

    def parse(self, raw_html: str):
        data = self._parser.parse(raw_html)
        return {
            "name": self.blood_center_name,
            "address": self.blood_center_address,
        } | data
