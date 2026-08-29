from bs4 import BeautifulSoup
import requests
import json

def test_connection():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    # Test request to REMA 1000 search
    url = "https://shop.rema1000.dk/varer/410817"
    response = requests.get(url, headers=headers)
    print(f"Status Code: {response.status_code}")

def search_rema1000(query: str):
    """
    Fetches product data from REMA 1000's internal JSON API.
    """
    url = f"https://api.digital.rema1000.dk/api/search/products?query={query}&page=1&per_page=12"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json"
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status() # Raise an error if the request fails

        # parse the JSON response
        json_data = response.json()
        results = []

        # Access the list of products located in the "data" array
        products = json_data.get('data', [])

        for item in products[:3]:
            name = item.get('name', 'Unknown')
            details = item.get('underline', '')
            full_name = f"{name} ({details})" if details else name

            # The price is stored in a list called 'prices'. Take the first active price.
            price_list = item.get('prices', [])
            price = 0.0

            if price_list:
                # Grab the first price object in the array
                price = price_list[0].get('price', 0.0)

            results.append({
                "store" : "REMA 1000",
                "name" : full_name.title(),
                "price" : price
            })

        return results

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
    # result = search_rema1000("PENNE FULDKORN")
    # print(result)

    result = search_lidl_api("Combino Penne Rigate", "Combino Penne Rigate")
    print(f"Price from Lidl API: {result}")

    # for item in result:
    #     print(f"Store: {item['store']}, Name: {item['name']}, Price: {item['price']}")



    # target = "Hakket kyllingekød"
    # result = search_lidl(target)
    # print(result)