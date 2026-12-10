from app.crawlers.base import BaseCrawler
from app.crawlers.hemoba.parser import Parser


class HemobaCrawler(BaseCrawler):
    URL = "http://www.hemoba.ba.gov.br/"

    def __init__(self):
        super().__init__()

        self.blood_center_name = "Hemoba"
        self.blood_center_address = "https://www.ba.gov.br/hemoba/onde-doar"

        self._parser = Parser()

    def fetch(self) -> str:
        response = self.client.download_html()
        return response.text

    def parse(self, raw_html: str):
        data = self._parser.parse(raw_html)
        return {
            "name": self.blood_center_name,
            "address": self.blood_center_address,
        } | data
