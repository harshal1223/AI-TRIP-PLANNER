import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging

from models import Destination, PointOfInterest, Weather, TripDay, Trip

def generate_itinerary(
    destination: Destination,
    start_date: datetime,
    end_date: datetime,
    points_of_interest: List[PointOfInterest],
    weather_forecast: List[Weather]
) -> Trip:
    """Generate a trip itinerary based on destination, dates, and points of interest."""
    logging.debug(f"Generating itinerary for {destination.name} from {start_date} to {end_date}")
    
    # Calculate the number of days in the trip
    num_days = (end_date - start_date).days + 1
    
    # Organize points of interest by category
    poi_by_category = {}
    for poi in points_of_interest:
        if poi.category not in poi_by_category:
            poi_by_category[poi.category] = []
        poi_by_category[poi.category].append(poi)
    
    # Create a mapping between date strings and weather
    weather_by_date = {w.date: w for w in weather_forecast}
    
    # Generate daily itinerary
    trip_days = []
    current_date = start_date
    
    for day in range(1, num_days + 1):
        date_str = current_date.strftime("%Y-%m-%d")
        
        # Get weather for the day
        weather = weather_by_date.get(date_str)
        
        # Select activities for the day
        morning_activity = None
        afternoon_activity = None
        evening_activity = None
        
        # Try to select activities based on weather and categories
        # For morning, prefer cultural activities like museums or historic sites
        morning_categories = ["museum", "historical", "tourist_attraction"]
        for category in morning_categories:
            if category in poi_by_category and poi_by_category[category]:
                morning_candidates = poi_by_category[category]
                if morning_candidates:
                    morning_activity = morning_candidates.pop(random.randint(0, len(morning_candidates) - 1))
                    break
        
        # If no suitable morning activity found, choose any available POI
        if not morning_activity and points_of_interest:
            available_pois = [p for p in points_of_interest if p not in [morning_activity]]
            if available_pois:
                morning_activity = available_pois.pop(random.randint(0, len(available_pois) - 1))
        
        # For afternoon, prefer outdoor activities if weather is good, indoor otherwise
        if weather and "rain" not in weather.description.lower() and "cloud" not in weather.description.lower():
            # Good weather - prefer outdoor activities
            afternoon_categories = ["nature", "tourist_attraction", "shopping"]
        else:
            # Bad weather - prefer indoor activities
            afternoon_categories = ["museum", "shopping", "entertainment"]
            
        for category in afternoon_categories:
            if category in poi_by_category and poi_by_category[category]:
                afternoon_candidates = [p for p in poi_by_category[category] if p != morning_activity]
                if afternoon_candidates:
                    afternoon_activity = afternoon_candidates.pop(random.randint(0, len(afternoon_candidates) - 1))
                    break
        
        # If no suitable afternoon activity found, choose any available POI
        if not afternoon_activity and points_of_interest:
            available_pois = [p for p in points_of_interest if p not in [morning_activity, afternoon_activity]]
            if available_pois:
                afternoon_activity = available_pois.pop(random.randint(0, len(available_pois) - 1))
        
        # For evening, prefer restaurants or entertainment
        evening_categories = ["restaurant", "entertainment"]
        for category in evening_categories:
            if category in poi_by_category and poi_by_category[category]:
                evening_candidates = [p for p in poi_by_category[category] 
                                     if p not in [morning_activity, afternoon_activity]]
                if evening_candidates:
                    evening_activity = evening_candidates.pop(random.randint(0, len(evening_candidates) - 1))
                    break
        
        # If no suitable evening activity found, choose any available POI
        if not evening_activity and points_of_interest:
            available_pois = [p for p in points_of_interest 
                             if p not in [morning_activity, afternoon_activity, evening_activity]]
            if available_pois:
                evening_activity = available_pois.pop(random.randint(0, len(available_pois) - 1))
        
        # Create a TripDay object
        trip_day = TripDay(
            day=day,
            date=date_str,
            weather=weather,
            morning_activity=morning_activity,
            afternoon_activity=afternoon_activity,
            evening_activity=evening_activity
        )
        
        trip_days.append(trip_day)
        current_date += timedelta(days=1)
    
    # Create the Trip object
    trip = Trip(
        destination=destination,
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=end_date.strftime("%Y-%m-%d"),
        days=trip_days,
        points_of_interest=points_of_interest,
        weather_forecast=weather_forecast
    )
    
    return trip
