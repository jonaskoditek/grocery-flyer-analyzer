from fastapi import FastAPI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

from scrapers.etilbudsavis import EtilbudsavisClient
from scrapers.lidl import LidlScraper
from scrapers.rema1000 import Rema1000Scraper
from scrapers.fotex import FotexScraper
from utils.cache import build_cache_from_env
from utils.llm_utils import LLMOperator

load_dotenv()

llm_operator = LLMOperator()
etilbudsavis_client = EtilbudsavisClient(cache=build_cache_from_env())

lidl_scraper = LidlScraper(llm_operator=llm_operator, etilbusdavis_client=etilbudsavis_client)
rema_scraper = Rema1000Scraper(llm_operator=llm_operator, etilbusdavis_client=etilbudsavis_client)
fotex_scraper = FotexScraper(llm_operator=llm_operator, etilbusdavis_client=etilbudsavis_client)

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
def get_lidl_deals(mode: str = "fitness"):
    recommendations = lidl_scraper.analyze_lidl_deals(mode=mode)

    return {
        "deals": recommendations,
        "count": len(recommendations)
    }   

@app.get("/rema1000_deals")
@app.get("/rema_deals")
def get_rema_deals(mode: str = "fitness"):
    deals = rema_scraper.analyze_rema_deals(mode=mode)

    return {
        "deals": deals,
        "count": len(deals)
    }

@app.get("/fotex_deals")
def get_fotex_deals(mode: str = "fitness"):
    recommendations = fotex_scraper.analyze_fotex_deals(mode=mode)

    return {
        "deals": recommendations,
        "count": len(recommendations)
    }