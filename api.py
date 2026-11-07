from fastapi import FastAPI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

from scrapers.lidl import LidlScraper
from scrapers.rema1000 import Rema1000Scraper
from scrapers.fotex import FotexScraper

load_dotenv()

app = FastAPI(title="Grocery Deal Scanner API")

# Enable CORS (Cross-Origin Resource Sharing) 
# This allow the API to be accessed from different domains (e.g., frontend application) 
# without security blocks
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all connections
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# define the endpoint (URL route)
@app.get("/health")
def health_check():
    # returned as JSON
    return {"status": "ok", "message": "Server is running smoothly :)"}

@app.get("/lidl_deals")
def get_lidl_deals():
    lidl_scraper = LidlScraper()
    recommendations = lidl_scraper.analyze_lidl_deals()

    return {
        "deals": recommendations,
        "count": len(recommendations)
    }   

@app.get("/rema_deals")
def get_rema_deals():
    rema_scraper = Rema1000Scraper()
    rema_watchlist = "config/rema_watchlist_config.yaml"
    deals = rema_scraper.analyze_rema_watchlist(rema_watchlist)

    return {
        "deals": deals,
        "count": len(deals)
    }

@app.get("/fotex_deals")
def get_fotex_deals():
    fotex_scraper = FotexScraper()
    recommendations = fotex_scraper.analzye_fotex_deals()

    return {
        "deals": recommendations,
        "count": len(recommendations)
    }