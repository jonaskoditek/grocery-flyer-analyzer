from bs4 import BeautifulSoup
import requests
import json
from datetime import datetime, timezone

def test_connection():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    # Test request to REMA 1000 search
    url = "https://shop.rema1000.dk/varer/410817"
    response = requests.get(url, headers=headers)
    print(f"Status Code: {response.status_code}")

def search_rema1000(id: int, product_name: str = None):
    """
    Fetches product data from REMA 1000's internal JSON API.
    """
    url = f"https://api.digital.rema1000.dk/api/search/products?query={id}&page=1&per_page=1"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json"
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status() # Raise an error if the request fails

        # parse the JSON response
        json_data = response.json()

        # save the json for debugging purposes
        with open("rema1000_response.json", "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=4)

        # Access the list of products located in the "data" array
        products = json_data.get('data', [])

        if not products:
            return {"name": product_name, "status": "Not Found", "price": 0.0}

        item = products[0]  # Take the first product from the list
        name = item.get('name', 'Unknown')

        details = item.get('underline', '')
        full_name = f"{name} ({details})" if details else name
        prices_array = item.get('prices', [])

        now = datetime.now(timezone.utc)
        is_on_sale = False 
        normal_price = 0.0
        current_price = 0.0

        for price_object in prices_array:
            start_date_str = datetime.fromisoformat(price_object.get('starting_at'))
            end_date_str = datetime.fromisoformat(price_object.get('ending_at'))

            if start_date_str <= now <= end_date_str:
                is_on_sale = price_object.get("is_campaign")
                current_price = price_object.get("price")

            elif price_object.get("is_campaign") == False:
                normal_price = price_object.get("price")

            if is_on_sale and normal_price:
                savings = normal_price - current_price
                status_text = f"🚨 DEAL! {current_price} DKK (Saves {savings:.2f} DKK), Normal price: {normal_price} DKK"
            else: 
                status_text = f"✅ {current_price} DKK"
            
        return {
            "status" : status_text,
            "price" : current_price
        }

    except requests.exceptions.RequestException as e:
        print(f"Network error fetching from REMA1000: {e}")
        return []

    except ValueError as e:
        print("Error: REMA 1000 did not return valid JSON.")
        return []

    except KeyError as e:
        print(f"Error parsing Rema 1000 data. Missing key: {e}")
        return []


def search_lidl(product_name: str):
    """
    Fetches product data directly from Lidl's hidden JSON API.
    Bypasses HTML parsing completely.
    """
    # We include ALL the mandatory parameters required by Lidl's Spring Boot backend
    url = "https://www.lidl.dk/q/api/category/h/fjerkrae/h10095753?assortment=DK&locale=da_DK&version=v2.0.0&sort=price&pageId=10068374%2F10095752%2F10095753"
    
    # We relax the Accept header and add standard browser headers to bypass the 406 error
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        "Accept": "*/*", # "Give me anything you have, don't be strict"
        "Accept-Language": "da-DK,da;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "keep-alive"
    }
    try:
        print(f"Fetching data from Lidl API...")
        response = requests.get(url, headers=headers)
        
        # If the response is not 200 OK, this will trigger the RequestException below
        response.raise_for_status()

        # Parse the JSON 
        json_data = response.json()
        
        for product in json_data.get("items", []):

            gridbox_data = product.get("gridbox", {}).get("data", {})

            name_of_product = gridbox_data.get("fullTitle", "Unknown Product")

            if product_name.lower() in name_of_product.lower():

                product_price = gridbox_data.get("price", {}).get("price", 0.0)
                product_weight = gridbox_data.get("price", {}).get("packaging", {}). get("text", "Unknown Weight")

                print(f"Product: {product_name}, Price: {product_price}, Weight: {product_weight}")

                return product_price

        return "Product not found in Lidl API."


    except requests.exceptions.RequestException as e:
        print(f"Network error: {e}")
        # If it fails again, let's print exactly what the server said back
        if response.text:
            print(f"Server response: {response.text[:200]}")
    except ValueError:
        print("Error: Lidl did not return valid JSON.")

    return "Error"

def search_lidl_api(query: str, exact_target_name: str):
    """
    Searches Lidl's API.
    """
    # Replace spaces with '+' for the URL (e.g., "Penne Rigate" -> "Penne+Rigate")
    formatted_query = query.replace(" ", "+")
    
    # Inject the query into the API URL
    url = f"https://www.lidl.dk/q/api/search?q={formatted_query}&sort=price&fetchsize=48&locale=da_DK&assortment=DK&offset=0&version=2.1.0"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "*/*",
        "Accept-Language": "da-DK,da;q=0.9,en-US;q=0.8,en;q=0.7"
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        json_data = response.json()
        
        # Navigate the JSON tree 
        products = json_data.get("items", [])
        
        for product in products:
            gridbox_data = product.get("gridbox", {}).get("data", {})
            if not gridbox_data:
                continue

            name_of_product = gridbox_data.get("fullTitle", "")

            # Match against the exact name from your YAML config
            if exact_target_name.lower() in name_of_product.lower():
                price = gridbox_data.get("price", {}).get("price", 0.0)
                return price

        return "Not Found"
    
    except Exception as e:
        print(f"Lidl Error: {e}")
        return "Error"


if __name__ == "__main__":
    result = search_rema1000("400546", "HK. GRISEKØD 8-12%")
    print(result)

    # result = search_lidl_api("Combino Penne Rigate", "Combino Penne Rigate")
    # print(f"Price from Lidl API: {result}")

    # for item in result:
    #     print(f"Store: {item['store']}, Name: {item['name']}, Price: {item['price']}")



    # target = "Hakket kyllingekød"
    # result = search_lidl(target)
    # print(result)