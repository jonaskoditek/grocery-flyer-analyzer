import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

from google import genai

from scrapers.rema1000 import Rema1000Scraper   
from scrapers.lidl import LidlScraper    
from utils.llm_utils import analyze_deals_with_llm
import json

def main():
    load_dotenv()

    #lidl_scraper = LidlScraper()
    #lidl_scraper.analyze_lidl_deals()

    rema_scraper = Rema1000Scraper()
    rema_watchlist = "config/rema_watchlist_config.yaml"
    rema_scraper.analyze_rema_watchlist(rema_watchlist)

if __name__ == "__main__":
    main()

