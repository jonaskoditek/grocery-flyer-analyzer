import pytest

from scrapers.fotex import FotexScraper
from scrapers.etilbudsavis import EtilbudsavisClient

def test_extract_package_size_standard_weight():
    etilbudsavis_client = EtilbudsavisClient()
    
    item = {
        "quantity": {
            "size": {"from": 500, "to": 500},
            "unit": {"symbol": "g"},
            "pieces": {"from": 1, "to": 1}
        },
        "description": ""
    }

    result = etilbudsavis_client.extract_package_size(item)

    assert result == "500 g"