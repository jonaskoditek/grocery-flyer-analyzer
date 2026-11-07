import json

from dotenv import load_dotenv
from google import genai

load_dotenv()  # Load environment variables from .env file

def analyze_deals_with_llm(deals: list):
    """
    Feeds a list of deals to the Gemini LLM to find the best matches for the user's request.
    """
    client = genai.Client()
    
    # only send a subset of keys to save tokens and keep the LLM focused
    compressed_deals = [
        {
            "id": item["id"],
            "name": item["name"],
            "price": item["current_price"],
            "unit": item["package_size"],
            "price_per_unit": item["price_per_unit"]
        } for item in deals
    ]
    
    # Convert list of dicts to a pretty JSON string to pass into the prompt
    deals_json = json.dumps(compressed_deals, ensure_ascii=False, indent=2)

    prompt = f"""
    You are an expert grocery shopping assistant. You help the user find the best deals from this flyer.
    
    Here is the list of all current deals in Denmark stores from either Lidl, Rema 1000, or Fotex, formatted as JSON:
    {deals_json}
    
    USER REQUEST:
    Find me best deals on meat, pasta, rice, frozen vegetables, milk, eggs, butter, bread, cheese, skyr, corn, beans, onions, chopped tomatoes, olive oil, black and green tea, and other groceries good for a body builder. Prioritize the cheapest price per kg.
    
    Analyze the deals based ONLY on the provided JSON. 
    Select the items that best match the user's request. 
    For deals active today, set status to "Active", otherwise for deals that are yet to start, set status to "Upcoming".
    Format your response as a valid JSON list with the Product Id, Product Name, Price, status, and a short 1-sentence reason why you picked it.
    Example format:
    [
      {{"id": 11151223, "name": "Løg", "price": 6.00, "status": "Active", "reason": "Essential aromatics for meal prep at an unbeatable 8,00 kr. per kg."}},
      {{"id": 11276652, "name": "MADVÆRKET Hakket grisekød", "price": 10.00, "status": "Upcoming", "reason": "Excellent budget-friendly lean-ish mince at just 33,33 kr. per kg, great for hitting daily protein goals."}}
    ]
    """
    
    print("🤖 Sending deals to Gemini for analysis...")
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite", # Using the newer, fast flash model
        input=prompt
    )
    
    return interaction.output_text