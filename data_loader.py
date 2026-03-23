import json
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).parent


class DataStore:
    def __init__(self):
        self.skus: list[dict] = []
        self.destinations: list[dict] = []
        self.market_configs: list[dict] = []
        self.knowledge_sources: list[dict] = []

        # Indexes
        self.skus_by_country: dict[str, list[dict]] = defaultdict(list)
        self.skus_by_code: dict[str, dict] = {}
        self.market_config_by_country: dict[str, dict] = {}
        self.destinations_by_code: dict[str, dict] = {}
        self.destinations_by_interest: dict[str, list[dict]] = defaultdict(list)
        self.knowledge_by_country: dict[str, dict] = {}

    def load(self):
        with open(BASE_DIR / "visasku.json") as f:
            self.skus = json.load(f)
        with open(BASE_DIR / "destination.json") as f:
            self.destinations = json.load(f)
        with open(BASE_DIR / "desitnationmarket.json") as f:
            self.market_configs = json.load(f)
        with open(BASE_DIR / "knowledgesources.json") as f:
            self.knowledge_sources = json.load(f)

        self._build_indexes()

    def _build_indexes(self):
        for sku in self.skus:
            self.skus_by_country[sku["countryCode"]].append(sku)
            self.skus_by_code[sku["skuCode"]] = sku

        for cfg in self.market_configs:
            self.market_config_by_country[cfg["destinationCountryCode"]] = cfg

        for dest in self.destinations:
            self.destinations_by_code[dest["destinationCountryCode"]] = dest
            for interest in dest.get("interests", []):
                self.destinations_by_interest[interest].append(dest)

        for ks in self.knowledge_sources:
            self.knowledge_by_country[ks["destinationCountryCode"]] = ks


store = DataStore()
