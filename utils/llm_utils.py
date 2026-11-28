import json
import re

from typing import Literal
from pydantic import BaseModel, Field, ValidationError
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # Load environment variables from .env file

class RecommendedDeal(BaseModel):
    id: str | int = Field(description="Exact deal ID from CURRENT_FLYER_DEALS.")
    name: str
    price: float
    status: Literal["Active", "Upcoming"]
    reason: str = Field(description="Short 1-sentence reason for picking this deal.")

class DealRecommendations(BaseModel):
    deals: list[RecommendedDeal]

class LLMOperator:
    """
    A helper class for interacting with the Gemini LLM.
    """
    def __init__(self):
        self.client = genai.Client()
        self.model = "gemini-3.5-flash-lite"  
        self.prompt_presets = {
            "fitness": "Find me all matching deals on meat, fish, pasta, rice, frozen vegetables, milk, eggs, butter, bread, cheese, skyr, corn, beans, onions, chopped tomatoes, olive oil, black and green tea, and other groceries good for a body builder. Prioritize high protein and cheapest price per kg.",
            "everyday": "Find me all matching deals on everyday household staples: meat, milk, butter, eggs, bread, cheese, coffee, fresh vegetables, fruit, pasta, rice, and affordable family dinner essentials.",
            "treats": "Find me all matching deals on snacks, chocolate, chips, ice cream, soda, beer, pastries, pizza, and weekend comfort food.",
        }

    def _compress_deals_to_json(self, deals: list) -> str:
        """Extracts the list of deals and converts it to JSON."""
        compressed_deals = [
            {
                "id": item["id"],
                "name": item["name"],
                "price": item["current_price"],
                "unit": item["package_size"],
                "price_per_unit": item["price_per_unit"]
            } for item in deals
        ]
        return json.dumps(compressed_deals, ensure_ascii=False)

    def analyze_deals_with_llm(
        self,
        deals: list,
        mode: str = "fitness",
        exclude_items: list | None = None
    ):
        """
        Feeds a list of deals to the LLM to find the best matches for the user's request.
        """
        
        compressed_deals_json = self._compress_deals_to_json(deals)

        user_request = self.prompt_presets.get(mode)
        if user_request is None:
            raise ValueError(f"Unsupported mode: {mode!r}. Use one of {list(self.prompt_presets)}.")

        if exclude_items:
            excluded_items_str = "\n".join(f"- {item}" for item in exclude_items)
            exclude_section = f"""
            ALREADY FOUND DEALS (DO NOT INCLUDE THESE):
            The user already has these deals in their watchlist:
            {excluded_items_str}
            RULE: Skip any flyer deal that covers the same product as an item above (for example, skip "Kohberg brød" at 10 kr if a Kohberg bread at 10 kr is already listed above).
            """

        prompt = f"""
        You are an expert grocery shopping assistant. You help the user find the best deals from this flyer.
        
        Here is the list of all current deals in Denmark stores from either Lidl, Rema 1000, or Fotex, formatted as JSON:
        CURRENT_FLYER_DEALS (JSON):
        {compressed_deals_json}
        
        USER REQUEST:
        {user_request}

        {exclude_section if exclude_items else ""}

        Analyze the deals based ONLY on the provided JSON. 
        Select up to the top 35 best-value deals from CURRENT_FLYER_DEALS that best match the user's request, prioritizing standout discounts and the lowest price per kg/unit.
        Make sure you include only food items and not non-food items like shampoo, soap, or cleaning products.
        For deals active today, set status to "Active", otherwise for deals that are yet to start, set status to "Upcoming".
        """
        
        print("🤖 Sending deals to Gemini for analysis...")
        interaction = self.client.interactions.create(
            model=self.model,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": DealRecommendations.model_json_schema()
            }
        )
        
        return interaction.output_text

    def format_recommended_items(self, llm_recommendations: str, all_deals: list):
        """Parses the LLM JSON output and matches against fetched deals from API using IDs"""
        #cleaned_json = re.sub(r"^```json\s*|\s*```$", "", llm_recommendations.strip(), flags=re.MULTILINE)

        try:
            parsed = DealRecommendations.model_validate_json(llm_recommendations)
        except ValidationError as e:
            print(f"Error validating LLM output: {e}")
            return []

        # Create a hash table for fast lookup
        all_deals_hash_table = {str(item["id"]): item for item in all_deals}

        validated_items = []
        seen_ids = set()

        for item in parsed.deals:
            item_id = str(item.id)

            # LLM hallucination check
            if item_id not in all_deals_hash_table:
                print(f"❌ Warning: Item with ID {item_id} not found in the original deals. This might be a hallucination by the LLM.")
                continue

            if item_id in seen_ids:
                continue

            seen_ids.add(item_id)
            validated_items.append(all_deals_hash_table[str(item_id)])

        return validated_items