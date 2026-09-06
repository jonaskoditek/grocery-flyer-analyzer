import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

from google import genai

from scrapers.rema1000 import Rema1000Scraper   
from scrapers.lidl import LidlScraper    
import json

def analyze_deals_with_llm(deals: list, user_prompt: str):
    """
    Feeds a compressed list of deals to the Gemini LLM for smart filtering and recommendations.
    """
    client = genai.Client()
    
    # We only send a subset of keys to save tokens and keep the LLM focused
    compressed_deals = [
        {
            "name": d["name"],
            "price": d["price"],
            "unit": d["weight"],
            "per_kg_or_L": d["price_per_unit"]
        } for d in deals
    ]
    
    # Convert list of dicts to a pretty JSON string to pass into the prompt
    deals_json = json.dumps(compressed_deals, ensure_ascii=False, indent=2)

    prompt = f"""
    You are an expert grocery shopping assistant. You help the user find the best deals from this week's flyer.
    
    Here is the list of all current Lidl deals in Denmark:
    {deals_json}
    
    USER REQUEST:
    "{user_prompt}"
    
    Analyze the deals based ONLY on the provided JSON. 
    Select the items that best match the user's request. 
    Format your response as a neat Markdown list with the Product Name, Price, and a short 1-sentence reason why you picked it.
    """
    
    print("🤖 Sending deals to Gemini for analysis...")
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite", # Using the newer, fast flash model
        input=prompt
    )
    
    return interaction.output_text

if __name__ == "__main__":
    load_dotenv()

    # 1. Fetch all items from Lidl API
    lidl_scraper = LidlScraper()
    all_deals = lidl_scraper.get_all_flyer_deals()

    # 2. feed the items to LLM to filter the items based on a prompt
    user_request = "Find me the 5 best deals on high-protein foods (like chicken, skyr, or protein puddings). Prioritize the cheapest price per kg."
    
    if all_deals:
        recommendations = analyze_deals_with_llm(all_deals, user_request)
        
        print("\n" + "="*50)
        print("🤖 GEMINI RECOMMENDATIONS")
        print("="*50)
        print(recommendations)
    else:
        print("No deals found to analyze.")
