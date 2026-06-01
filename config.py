import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
WEATHER_API_KEY = os.getenv('WEATHER_API_KEY')
FOURSQUARE_API_KEY = os.getenv('FOURSQUARE_API_KEY')

# API Base URLs
WEATHER_API_BASE_URL = "https://api.weatherapi.com/v1"
FOURSQUARE_API_BASE_URL = "https://api.foursquare.com/v3"