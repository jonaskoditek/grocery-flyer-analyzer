import pytest

from scrapers.fotex import FotexScraper

def test_extract_package_size_standard_weight():
    fotex_scraper = FotexScraper()
    
    item = {
        "quantity": {
            "size": {"from": 500, "to": 500},
            "unit": {"symbol": "g"},
            "pieces": {"from": 1, "to": 1}
        },
        "description": ""
    }

    result = fotex_scraper.extract_package_size(item)

    assert result == "500 g"