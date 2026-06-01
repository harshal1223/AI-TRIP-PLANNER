import requests
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from models import Destination, PointOfInterest, Weather
from config import FOURSQUARE_API_KEY, WEATHER_API_KEY

# API endpoints
FOURSQUARE_BASE_URL = "https://api.foursquare.com/v3"
WEATHER_API_BASE_URL = "https://api.weatherapi.com/v1"

def get_place_description(name: str, country: str, lat: float, lon: float) -> str:
    """Get a description for a place using Foursquare."""
    try:
        headers = {
            "Authorization": FOURSQUARE_API_KEY,
            "accept": "application/json"
        }
        params = {
            "ll": f"{lat},{lon}",
            "radius": 1000,
            "limit": 5,
            "sort": "RATING"
        }
        
        response = requests.get(f"{FOURSQUARE_BASE_URL}/places/search", headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        
        # Create a description based on the data
        if data.get("results", []):
            description = f"{name} is a popular destination in {country}. "
            features = set()
            
            for place in data["results"]:
                categories = place.get("categories", [])
                for category in categories:
                    category_name = category.get("name", "").lower()
                    if any(keyword in category_name for keyword in ["museum", "historic", "cultural", "nature", "beach", "mountain"]):
                        features.add(category_name)
            
            if features:
                description += f"It is known for its {', '.join(features)}."
            else:
                description += "It offers a variety of attractions for visitors."
                
            return description
        else:
            return f"{name} is a destination in {country}. Explore its unique culture and attractions."
    
    except Exception as e:
        logging.error(f"Error getting place description: {str(e)}")
        return f"{name} is a beautiful destination in {country}."

def get_points_of_interest(lat: float, lon: float, categories: List[str]) -> List[PointOfInterest]:
    """Get points of interest near a location based on categories."""
    logging.debug(f"Getting points of interest at ({lat}, {lon}) for categories: {categories}")
    
    try:
        # Map user-friendly categories to Foursquare category IDs
        category_mapping = {
            "tourist_attraction": "16000",  # Landmarks & Outdoors
            "historical": "16000",
            "museums": "10027",
            "food": "13065",
            "restaurant": "13065",
            "nature": "16000",
            "shopping": "17000",
            "entertainment": "10000"
        }
        
        # Convert user categories to API categories
        api_categories = []
        for category in categories:
            if category in category_mapping:
                api_categories.append(category_mapping[category])
        
        headers = {
            "Authorization": FOURSQUARE_API_KEY,
            "accept": "application/json"
        }
        params = {
            "ll": f"{lat},{lon}",
            "radius": 5000,  # 5km
            "categories": ",".join(set(api_categories)),
            "limit": 20,
            "sort": "RATING"
        }
        
        response = requests.get(f"{FOURSQUARE_BASE_URL}/places/search", headers=headers, params=params)
        response.raise_for_status()
        
        places_data = response.json().get("results", [])
        points_of_interest = []
        
        for place in places_data:
            name = place.get("name", "Unknown")
            location = place.get("location", {})
            
            # Determine category
            category = "attraction"
            if place.get("categories"):
                cat_name = place["categories"][0].get("name", "").lower()
                if "restaurant" in cat_name or "food" in cat_name:
                    category = "restaurant"
                elif "museum" in cat_name:
                    category = "museum"
                elif "historic" in cat_name:
                    category = "historical"
                elif any(word in cat_name for word in ["park", "beach", "mountain", "nature"]):
                    category = "nature"
                elif "shop" in cat_name or "mall" in cat_name:
                    category = "shopping"
                elif any(word in cat_name for word in ["entertainment", "cinema", "theatre"]):
                    category = "entertainment"
            
            # Get address
            address = ", ".join(filter(None, [
                location.get("address"),
                location.get("locality"),
                location.get("region")
            ]))
            
            # Get rating (Foursquare uses 0-10 scale, convert to 0-5)
            rating = float(place.get("rating", 0)) / 2 if place.get("rating") else 0
            
            poi = PointOfInterest(
                name=name,
                category=category,
                description=f"A popular {category} in {location.get('locality', 'the area')}.",
                latitude=float(location.get("lat", lat)),
                longitude=float(location.get("lng", lon)),
                address=address or None,
                rating=rating
            )
            
            points_of_interest.append(poi)
        
        return points_of_interest
    
    except Exception as e:
        logging.error(f"Error getting points of interest: {str(e)}")
        return []

def get_weather_forecast(lat: float, lon: float, start_date: datetime, end_date: datetime) -> List[Weather]:
    """Get weather forecast for a location and date range."""
    logging.debug(f"Getting weather forecast at ({lat}, {lon}) from {start_date} to {end_date}")
    
    try:
        days = min((end_date - start_date).days + 1, 14)  # WeatherAPI.com supports up to 14 days
        
        params = {
            "key": WEATHER_API_KEY,
            "q": f"{lat},{lon}",
            "days": days,
            "aqi": "no"
        }
        
        response = requests.get(f"{WEATHER_API_BASE_URL}/forecast.json", params=params)
        response.raise_for_status()
        
        forecast_data = response.json()
        weather_forecasts = []
        
        for day in forecast_data["forecast"]["forecastday"]:
            weather = Weather(
                date=day["date"],
                temperature=day["day"]["avgtemp_c"],
                description=day["day"]["condition"]["text"],
                icon=day["day"]["condition"]["icon"].split("/")[-1]
            )
            weather_forecasts.append(weather)
        
        # If we need more days than the API provides, use the last day's forecast
        current_date = start_date + timedelta(days=len(weather_forecasts))
        while len(weather_forecasts) < (end_date - start_date).days + 1:
            last_weather = weather_forecasts[-1]
            weather = Weather(
                date=current_date.strftime("%Y-%m-%d"),
                temperature=last_weather.temperature,
                description="Forecast unavailable",
                icon="01d"
            )
            weather_forecasts.append(weather)
            current_date += timedelta(days=1)
        
        return weather_forecasts
    
    except Exception as e:
        logging.error(f"Error getting weather forecast: {str(e)}")
        return [Weather(
            date=date.strftime("%Y-%m-%d"),
            temperature=20.0,
            description="Forecast unavailable",
            icon="01d"
        ) for date in [start_date + timedelta(days=i) for i in range((end_date - start_date).days + 1)]]


def search_destinations(query: str) -> List[Destination]:
    """Search for destinations using Foursquare API."""
    try:
        headers = {
            "Authorization": FOURSQUARE_API_KEY,
            "accept": "application/json"
        }
        params = {
            "query": query,
            "categories": "16000",  # Places & Landmarks category
            "limit": 10,
            "sort": "RELEVANCE"
        }
        
        response = requests.get(f"{FOURSQUARE_BASE_URL}/places/search", headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        destinations = []
        
        for place in data.get("results", []):
            name = place.get("name", "Unknown")
            location = place.get("location", {})
            country = location.get("country", "Unknown")
            
            # Get place description
            description = get_place_description(
                name,
                country,
                float(location.get("lat", 0)),
                float(location.get("lng", 0))
            )
            
            destination = Destination(
                name=name,
                country=country,
                description=description,
                image_url=f"https://api.mapbox.com/styles/v1/mapbox/streets-v11/static/{location.get('lng', 0)},{location.get('lat', 0)},10,0/600x400?access_token=YOUR_MAPBOX_TOKEN",
                latitude=float(location.get("lat", 0)),
                longitude=float(location.get("lng", 0))
            )
            destinations.append(destination)
        
        return destinations
    
    except Exception as e:
        logging.error(f"Error searching destinations: {str(e)}")
        return []


def get_destination_details(destination_name: str) -> Optional[Destination]:
    """Get detailed information about a specific destination."""
    try:
        headers = {
            "Authorization": FOURSQUARE_API_KEY,
            "accept": "application/json"
        }
        params = {
            "query": destination_name,
            "categories": "16000",  # Places & Landmarks category
            "limit": 1,
            "sort": "RELEVANCE"
        }
        
        response = requests.get(f"{FOURSQUARE_BASE_URL}/places/search", headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        if not data.get("results"):
            logging.warning(f"No results found for destination: {destination_name}")
            return None
            
        place = data["results"][0]
        name = place.get("name", destination_name)
        location = place.get("location", {})
        country = location.get("country", "Unknown")
        lat = float(location.get("lat", 0))
        lon = float(location.get("lng", 0))
        
        # Get place description
        description = get_place_description(name, country, lat, lon)
        
        # Create destination object
        destination = Destination(
            name=name,
            country=country,
            description=description,
            image_url=f"https://api.mapbox.com/styles/v1/mapbox/streets-v11/static/{lon},{lat},10,0/600x400?access_token=YOUR_MAPBOX_TOKEN",
            latitude=lat,
            longitude=lon
        )
        
        return destination
    
    except Exception as e:
        logging.error(f"Error getting destination details: {str(e)}")
        return None