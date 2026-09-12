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

    # 1. Fetch all items from Lidl API
    lidl_scraper = LidlScraper()
    # all_deals = lidl_scraper.get_all_flyer_deals()
    
    # if all_deals:
    #     recommendations = analyze_deals_with_llm(all_deals)
        
    #     print("\n" + "="*50)
    #     print("🤖 GEMINI RECOMMENDATIONS")
    #     print("="*50)
    #     print(recommendations)
    # else:
    #     print("No deals found to analyze.")
    lidl_scraper.analyze_lidl_deals()

    # rema_scraper = Rema1000Scraper()
    # rema_watchlist = "config/rema_watchlist_config.yaml"
    # rema_scraper.analyze_rema_watchlist(rema_watchlist)

if __name__ == "__main__":
    main()

