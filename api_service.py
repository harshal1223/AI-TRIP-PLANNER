import requests
import logging
from typing import List, Optional
from datetime import datetime
from models import Location, Weather, Venue
from config import WEATHER_API_KEY, FOURSQUARE_API_KEY, WEATHER_API_BASE_URL, FOURSQUARE_API_BASE_URL

def search_location(query: str) -> Optional[Location]:
    """Search for a location using WeatherAPI"""
    try:
        params = {
            'key': WEATHER_API_KEY,
            'q': query
        }
        response = requests.get(f"{WEATHER_API_BASE_URL}/search.json", params=params)
        response.raise_for_status()
        
        data = response.json()
        if not data:
            return None
            
        location = data[0]
        return Location(
            name=location['name'],
            country=location['country'],
            region=location['region'],
            latitude=location['lat'],
            longitude=location['lon']
        )
    except Exception as e:
        logging.error(f"Error searching location: {str(e)}")
        return None

def get_weather_forecast(location: Location, days: int = 7) -> List[Weather]:
    """Get weather forecast for a location"""
    try:
        params = {
            'key': WEATHER_API_KEY,
            'q': f"{location.latitude},{location.longitude}",
            'days': days
        }
        response = requests.get(f"{WEATHER_API_BASE_URL}/forecast.json", params=params)
        response.raise_for_status()
        
        data = response.json()
        forecast = []
        
        for day in data['forecast']['forecastday']:
            forecast.append(Weather(
                date=day['date'],
                max_temp_c=day['day']['maxtemp_c'],
                min_temp_c=day['day']['mintemp_c'],
                avg_temp_c=day['day']['avgtemp_c'],
                condition=day['day']['condition']['text'],
                icon=day['day']['condition']['icon']
            ))
        
        return forecast
    except Exception as e:
        logging.error(f"Error getting weather forecast: {str(e)}")
        return []

def get_venues(location: Location, query: str = '') -> List[Venue]:
    """Get venues near a location using Foursquare API"""
    try:
        headers = {
            'Authorization': FOURSQUARE_API_KEY,
            'Accept': 'application/json'
        }
        params = {
            'll': f"{location.latitude},{location.longitude}",
            'radius': 5000,
            'limit': 10
        }
        if query:
            params['query'] = query
            
        response = requests.get(
            f"{FOURSQUARE_API_BASE_URL}/places/search",
            headers=headers,
            params=params
        )
        response.raise_for_status()
        
        data = response.json()
        venues = []
        
        for place in data.get('results', []):
            venue_location = place.get('location', {})
            venues.append(Venue(
                name=place.get('name', 'Unknown'),
                category=place['categories'][0]['name'] if place.get('categories') else 'Unknown',
                address=venue_location.get('formatted_address', 'No address available'),
                rating=place.get('rating'),
                description=place.get('description', 'No description available'),
                latitude=venue_location.get('lat', location.latitude),
                longitude=venue_location.get('lng', location.longitude)
            ))
        
        return venues
    except Exception as e:
        logging.error(f"Error getting venues: {str(e)}")
        return []