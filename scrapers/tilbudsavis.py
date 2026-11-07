import requests
import json

class TilbudsavisScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "*/*",
            "Content-Type": "application/json; charset=UTF-8",
            "Origin": "https://www.tilbudsavis.dk",
            "Referer": "https://www.tilbudsavis.dk/"
        })

    def search_tilbudsavis_api(self, query: str = "Mælk", limit: int = 25):
        url = "https://api.etilbudsavis.dk/v2/offers/search"

        params = {
            "query": query,
            "limit": limit
        }

        response = self.session.get(url, params=params)
        response.raise_for_status()

        response_data = response.json()

        # save to json for debugging purposes
        with open("tilbudsavis_response.json", "w", encoding="utf-8") as f:
            json.dump(response_data, f, ensure_ascii=False, indent=4)

        return response_data

if __name__ == "__main__":
    scraper = TilbudsavisScraper()
    data = scraper.search_tilbudsavis_api(query="Pitabrød", limit=2)