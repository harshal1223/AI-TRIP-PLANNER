import logging
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re

from models import Destination, PointOfInterest, Weather, Trip, TripDay, TravelTip
from web_scraper import get_destination_info, get_travel_tips

def enhance_itinerary(
    destination: Destination,
    start_date: datetime,
    end_date: datetime,
    points_of_interest: List[PointOfInterest],
    weather_forecast: List[Weather]
) -> Trip:
    """Generate an enhanced trip itinerary with more detailed information."""
    logging.debug(f"Generating enhanced itinerary for {destination.name} from {start_date} to {end_date}")
    
    # Get additional destination information through web scraping
    additional_info = get_destination_info(f"{destination.name}, {destination.country}")
    if additional_info:
        # Extract useful information from the scraped content
        enhanced_description = extract_useful_description(additional_info, destination.description)
        if enhanced_description:
            destination.description = enhanced_description
    
    # Get travel tips text
    travel_tips_text = get_travel_tips(f"{destination.name}, {destination.country}")
    
    # Calculate the number of days in the trip
    num_days = (end_date - start_date).days + 1
    
    # Organize points of interest by category and rating
    poi_by_category = {}
    for poi in points_of_interest:
        if poi.category not in poi_by_category:
            poi_by_category[poi.category] = []
        poi_by_category[poi.category].append(poi)
    
    # Sort each category by rating (if available)
    for category in poi_by_category:
        poi_by_category[category] = sorted(
            poi_by_category[category], 
            key=lambda x: x.rating if x.rating is not None else 0, 
            reverse=True
        )
    
    # Create a mapping between date strings and weather
    weather_by_date = {w.date: w for w in weather_forecast}
    
    # Generate daily itinerary with thematic days
    trip_days = []
    current_date = start_date
    
    # Define day themes for longer trips
    day_themes = {
        1: "Orientation & Major Landmarks",
        2: "Local Culture & Museums",
        3: "Food & Markets",
        4: "Nature & Outdoors",
        5: "Shopping & Entertainment"
    }
    
    # For shorter trips, adjust the themes
    if num_days < 5:
        day_themes = {
            1: "Major Landmarks & Culture",
            2: "Local Food & Markets",
            3: "Nature & Shopping"
        }
    
    for day in range(1, num_days + 1):
        date_str = current_date.strftime("%Y-%m-%d")
        
        # Get weather for the day
        weather = weather_by_date.get(date_str)
        
        # Adjust activities based on day theme and weather
        theme = day_themes.get(day % len(day_themes) + 1 if day > len(day_themes) else day, "Exploration Day")
        
        # Select activities that match the theme
        morning_activity = None
        afternoon_activity = None
        evening_activity = None
        
        # Choose thematic activities
        if "Landmarks" in theme:
            preferred_categories = ["tourist_attraction", "historical"]
        elif "Culture" in theme or "Museums" in theme:
            preferred_categories = ["museum", "historical"]
        elif "Food" in theme or "Markets" in theme:
            preferred_categories = ["restaurant", "shopping"]
        elif "Nature" in theme or "Outdoors" in theme:
            preferred_categories = ["nature", "tourist_attraction"]
        elif "Shopping" in theme or "Entertainment" in theme:
            preferred_categories = ["shopping", "entertainment"]
        else:
            preferred_categories = ["tourist_attraction", "museum", "restaurant"]
        
        # Adjust for weather conditions
        if weather and ("rain" in weather.description.lower() or "storm" in weather.description.lower()):
            # Bad weather - prioritize indoor activities
            indoor_categories = ["museum", "shopping", "entertainment", "restaurant"]
            preferred_categories = [c for c in preferred_categories if c in indoor_categories] or indoor_categories
        
        # Select morning activity based on theme
        for category in preferred_categories:
            if category in poi_by_category and poi_by_category[category]:
                candidates = poi_by_category[category]
                if candidates:
                    # Pop a top-rated POI for this category
                    morning_activity = candidates.pop(0)
                    break
        
        # Select afternoon activity (different from morning)
        afternoon_categories = preferred_categories.copy()
        for category in afternoon_categories:
            if category in poi_by_category and poi_by_category[category]:
                candidates = [p for p in poi_by_category[category] if p != morning_activity]
                if candidates:
                    afternoon_activity = candidates.pop(0)
                    break
        
        # Evening activity - prioritize restaurants or entertainment
        evening_categories = ["restaurant", "entertainment"]
        for category in evening_categories:
            if category in poi_by_category and poi_by_category[category]:
                candidates = [p for p in poi_by_category[category] 
                             if p not in [morning_activity, afternoon_activity]]
                if candidates:
                    evening_activity = candidates.pop(0)
                    break
        
        # Fill in any missing activities with available POIs
        all_used_pois = [p for p in [morning_activity, afternoon_activity, evening_activity] if p is not None]
        available_pois = [p for p in points_of_interest if p not in all_used_pois]
        
        if not morning_activity and available_pois:
            morning_activity = available_pois.pop(random.randint(0, len(available_pois) - 1))
            all_used_pois.append(morning_activity)
            available_pois = [p for p in points_of_interest if p not in all_used_pois]
            
        if not afternoon_activity and available_pois:
            afternoon_activity = available_pois.pop(random.randint(0, len(available_pois) - 1))
            all_used_pois.append(afternoon_activity)
            available_pois = [p for p in points_of_interest if p not in all_used_pois]
            
        if not evening_activity and available_pois:
            evening_activity = available_pois.pop(random.randint(0, len(available_pois) - 1))
        
        # Generate day notes based on theme and weather
        day_notes = generate_day_notes(theme, weather, morning_activity, afternoon_activity, evening_activity)
        
        # Create a TripDay object with theme and notes
        trip_day = TripDay( # type: ignore
            day=day,
            date=date_str,
            theme=theme,
            weather=weather,
            morning_activity=morning_activity,
            afternoon_activity=afternoon_activity,
            evening_activity=evening_activity,
            day_notes=day_notes
        )
        
        trip_days.append(trip_day)
        current_date += timedelta(days=1)
    
    # Generate travel tips from the scraped content
    travel_tips_list = generate_travel_tips(travel_tips_text, destination.name)
    
    # Generate packing suggestions based on weather and activities
    packing_suggestions = generate_packing_suggestions(weather_forecast, points_of_interest)
    
    # Generate a trip summary
    trip_summary = generate_trip_summary(destination, start_date, end_date, trip_days)
    
    # Estimate a budget
    estimated_budget = estimate_budget(destination, num_days, points_of_interest)
    
    # Create the Trip object
    trip = Trip(
        destination=destination,
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=end_date.strftime("%Y-%m-%d"),
        days=trip_days,
        points_of_interest=points_of_interest,
        weather_forecast=weather_forecast,
        travel_tips=travel_tips_list,
        trip_summary=trip_summary,
        packing_suggestions=packing_suggestions,
        estimated_budget=estimated_budget
    )
    
    return trip

def generate_day_notes(
    theme: str, 
    weather: Optional[Weather], 
    morning_activity: Optional[PointOfInterest], 
    afternoon_activity: Optional[PointOfInterest], 
    evening_activity: Optional[PointOfInterest]
) -> str:
    """Generate helpful notes for each day based on theme and weather."""
    notes = []
    
    # Theme-based recommendations
    if "Landmarks" in theme:
        notes.append("Take plenty of photos at the landmarks today.")
    elif "Culture" in theme or "Museums" in theme:
        notes.append("Immerse yourself in the local culture and history today.")
    elif "Food" in theme or "Markets" in theme:
        notes.append("Try local specialties and consider taking a food tour.")
    elif "Nature" in theme or "Outdoors" in theme:
        notes.append("Wear comfortable shoes for outdoor exploration.")
    elif "Shopping" in theme or "Entertainment" in theme:
        notes.append("Check for local performances or shows in the evening.")
    
    # Weather-based recommendations
    if weather:
        if "rain" in weather.description.lower() or "storm" in weather.description.lower():
            notes.append(f"Bring an umbrella as {weather.description} is forecasted.")
        elif "snow" in weather.description.lower():
            notes.append(f"Dress warmly as {weather.description} is forecasted.")
        elif weather.temperature > 30:  # Hot day
            notes.append("It will be very hot today. Stay hydrated and use sunscreen.")
        elif weather.temperature < 10:  # Cold day
            notes.append("It will be cold today. Dress in layers to stay warm.")
    
    # Activity-specific notes
    activities = [p for p in [morning_activity, afternoon_activity, evening_activity] if p is not None]
    categories = [act.category for act in activities]
    
    if "museum" in categories:
        notes.append("Many museums offer audio guides for enhanced experiences.")
    if "restaurant" in categories:
        notes.append("Consider making reservations for popular restaurants.")
    if "nature" in categories:
        notes.append("Check the local visitor center for trail maps and information.")
    
    # Return combined notes or default message
    if notes:
        return " ".join(notes)
    else:
        return "Enjoy your day exploring the destination!"


def generate_travel_tips(travel_tips_text: Optional[str], destination_name: str):
    """Generate a list of travel tips from scraped content or defaults."""
    
    tips = []
    
    # Default tips by category
    default_tips = {
        "safety": [
            "Keep your valuables secure and be aware of your surroundings.",
            "Save emergency contacts and know the local emergency number.",
            "Purchase travel insurance before your trip."
        ],
        "transportation": [
            "Research public transportation options before arriving.",
            "Consider getting a local transit pass for cost savings.",
            "Download maps for offline use to navigate without data."
        ],
        "culture": [
            "Learn a few basic phrases in the local language.",
            "Research local customs and etiquette before your trip.",
            "Respect local traditions and dress codes, especially at religious sites."
        ],
        "money": [
            "Inform your bank of your travel plans to avoid card blocks.",
            "Carry a mix of payment options (cash, cards) while traveling.",
            "Check if your credit card charges foreign transaction fees."
        ],
        "health": [
            "Pack any necessary medications and a basic first aid kit.",
            "Stay hydrated and protect yourself from the sun.",
            "Know where the nearest medical facilities are located."
        ]
    }
    
    # Extract tips from scraped content if available
    extracted_tips = {}
    if travel_tips_text:
        paragraphs = travel_tips_text.split("\n\n")
        
        # Look for paragraphs that contain tip-like content
        for p in paragraphs:
            p = p.strip()
            if len(p) < 20:
                continue
                
            # Classify paragraph into a category
            if any(word in p.lower() for word in ["safe", "security", "scam", "thief", "crime"]):
                category = "safety"
            elif any(word in p.lower() for word in ["transport", "bus", "train", "taxi", "car", "walk"]):
                category = "transportation"
            elif any(word in p.lower() for word in ["custom", "tradition", "culture", "local", "greeting"]):
                category = "culture"
            elif any(word in p.lower() for word in ["money", "currency", "credit", "cash", "tip", "price"]):
                category = "money"
            elif any(word in p.lower() for word in ["health", "medical", "hospital", "doctor", "vaccine"]):
                category = "health"
            else:
                continue
                
            if category not in extracted_tips:
                extracted_tips[category] = []
                
            # Clean and format the tip
            tip = re.sub(r'\s+', ' ', p)
            if len(tip) > 150:
                tip = tip[:147] + "..."
                
            extracted_tips[category].append(tip)
    
    # Combine extracted tips with defaults, prioritizing extracted ones
    for category in default_tips:
        category_tips = extracted_tips.get(category, []) or default_tips[category]
        # Use at most 2 tips per category
        for tip_text in category_tips[:2]:
            tips.append(TravelTip(category=category, tip=tip_text)) # type: ignore
    
    return tips


def generate_packing_suggestions(weather_forecast: List[Weather], points_of_interest: List[PointOfInterest]) -> List[str]:
    """Generate packing suggestions based on weather and planned activities."""
    suggestions = []
    
    # Essentials everyone should pack
    essentials = [
        "Passport and travel documents",
        "Money, credit cards, and local currency",
        "Phone and charger",
        "Travel adapter if needed",
        "Basic toiletries"
    ]
    suggestions.extend(essentials)
    
    # Weather-based suggestions
    weather_items = set()
    has_rain = False
    has_snow = False
    max_temp = -100
    min_temp = 100
    
    for weather in weather_forecast:
        if "rain" in weather.description.lower() or "shower" in weather.description.lower():
            has_rain = True
        if "snow" in weather.description.lower():
            has_snow = True
        if weather.temperature > max_temp:
            max_temp = weather.temperature
        if weather.temperature < min_temp:
            min_temp = weather.temperature
    
    if has_rain:
        weather_items.add("Umbrella or raincoat")
    if has_snow:
        weather_items.add("Warm coat and gloves")
        weather_items.add("Waterproof boots")
    if max_temp > 25:  # Hot days
        weather_items.add("Sunscreen and sunglasses")
        weather_items.add("Light, breathable clothing")
        weather_items.add("Hat for sun protection")
    if min_temp < 15:  # Cool days
        weather_items.add("Jacket or sweater for cooler temperatures")
    if max_temp - min_temp > 10:  # Large temperature variations
        weather_items.add("Layered clothing for changing temperatures")
    
    suggestions.extend(list(weather_items))
    
    # Activity-based suggestions
    categories = [poi.category for poi in points_of_interest]
    activity_items = set()
    
    if "beach" in categories or "nature" in categories:
        activity_items.add("Comfortable walking shoes")
        activity_items.add("Water bottle")
        if "beach" in categories:
            activity_items.add("Swimwear and beach towel")
    
    if "museum" in categories or "tourist_attraction" in categories:
        activity_items.add("Guidebook or offline maps")
        activity_items.add("Camera")
    
    if "restaurant" in categories or "entertainment" in categories:
        activity_items.add("One smart outfit for dining out")
    
    suggestions.extend(list(activity_items))
    
    return suggestions


def generate_trip_summary(
    destination: Destination, 
    start_date: datetime, 
    end_date: datetime, 
    trip_days: List[TripDay]
) -> str:
    """Generate a concise summary of the entire trip."""
    num_days = (end_date - start_date).days + 1
    
    # Count activity types
    activity_categories = []
    for day in trip_days:
        if day.morning_activity:
            activity_categories.append(day.morning_activity.category)
        if day.afternoon_activity:
            activity_categories.append(day.afternoon_activity.category)
        if day.evening_activity:
            activity_categories.append(day.evening_activity.category)
    
    category_counts = {}
    for category in activity_categories:
        if category not in category_counts:
            category_counts[category] = 0
        category_counts[category] += 1
    
    # Identify top activities
    top_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
    top_categories = [cat.replace('_', ' ').title() for cat, _ in top_categories[:3]]
    
    # Build summary
    summary_parts = []
    
    # Intro sentence
    if num_days == 1:
        summary_parts.append(f"A perfect day trip to {destination.name}, {destination.country}.")
    elif num_days <= 3:
        summary_parts.append(f"A short {num_days}-day getaway to {destination.name}, {destination.country}.")
    elif num_days <= 7:
        summary_parts.append(f"A week-long adventure in {destination.name}, {destination.country}.")
    else:
        summary_parts.append(f"An extended {num_days}-day journey through {destination.name}, {destination.country}.")
    
    # Activities summary
    if top_categories:
        if len(top_categories) == 1:
            summary_parts.append(f"Your trip focuses on {top_categories[0]}.")
        elif len(top_categories) == 2:
            summary_parts.append(f"Your itinerary highlights {top_categories[0]} and {top_categories[1]}.")
        else:
            summary_parts.append(f"Your journey features {top_categories[0]}, {top_categories[1]}, and {top_categories[2]}.")
    
    # Weather summary
    weather_descriptions = [day.weather.description for day in trip_days if day.weather]
    if weather_descriptions:
        common_weather = max(set(weather_descriptions), key=weather_descriptions.count)
        summary_parts.append(f"Expect mostly {common_weather.lower()} during your visit.")
    
    # Final touch
    summary_parts.append(f"Each day is organized with morning, afternoon, and evening activities to make the most of your time in {destination.name}.")
    
    return " ".join(summary_parts)


def estimate_budget(
    destination: Destination, 
    num_days: int, 
    points_of_interest: List[PointOfInterest]
) -> str:
    """Estimate a budget range for the trip."""
    # Base costs per day by country affordability (very rough estimates)
    country_cost_tiers = {
        # Expensive countries
        "switzerland": 150, "norway": 140, "iceland": 140, "japan": 120, "denmark": 130,
        "sweden": 120, "finland": 120, "singapore": 120, "australia": 110, "ireland": 110,
        "united kingdom": 110, "france": 100, "netherlands": 100, "germany": 100, "canada": 100,
        "united states": 100, "italy": 100, "belgium": 100, "austria": 100, "israel": 100,
        
        # Mid-range countries
        "spain": 80, "south korea": 80, "portugal": 70, "greece": 70, "slovenia": 70,
        "czech republic": 60, "croatia": 60, "estonia": 60, "poland": 50, "hungary": 50,
        "slovakia": 50, "latvia": 50, "lithuania": 50, "malaysia": 50, "mexico": 50,
        
        # Budget-friendly countries
        "thailand": 40, "vietnam": 40, "indonesia": 40, "philippines": 40, "india": 30,
        "cambodia": 30, "nepal": 30, "bolivia": 30, "colombia": 40, "peru": 40,
        "morocco": 40, "egypt": 40, "south africa": 50, "turkey": 50, "brazil": 50
    }
    
    # Determine base cost tier
    country_lower = destination.country.lower()
    base_cost = 80  # Default mid-range if country not found
    
    for country, cost in country_cost_tiers.items():
        if country in country_lower:
            base_cost = cost
            break
    
    # Adjust for destination type
    if "city" in destination.name.lower() or "capital" in destination.name.lower():
        base_cost *= 1.2  # Cities tend to be more expensive
    elif "island" in destination.name.lower() or "resort" in destination.name.lower():
        base_cost *= 1.3  # Islands and resorts tend to be pricier
    
    # Accommodation (per day)
    accommodation_cost = base_cost
    
    # Food (per day, 3 meals)
    food_cost = base_cost * 0.7
    
    # Transportation (per day)
    transport_cost = base_cost * 0.3
    
    # Activities and entrance fees
    museums_count = len([poi for poi in points_of_interest if poi.category == "museum"])
    attractions_count = len([poi for poi in points_of_interest if poi.category in ["tourist_attraction", "historical"]])
    
    # Estimate cost for activities
    activity_cost = (museums_count * base_cost * 0.15) + (attractions_count * base_cost * 0.2)
    activity_cost_per_day = activity_cost / num_days
    
    # Daily cost
    daily_cost = accommodation_cost + food_cost + transport_cost + activity_cost_per_day
    
    # Total trip cost range (with some variability)
    low_estimate = int(daily_cost * num_days * 0.8)
    high_estimate = int(daily_cost * num_days * 1.2)
    
    # Format currency - use USD as default
    currency = "USD"
    
    return f"${low_estimate}-${high_estimate} {currency} for {num_days} days"


def extract_useful_description(text: str, fallback_description: str) -> str:
    """Extract a useful description from scraped text."""
    if not text:
        return fallback_description
        
    # Try to find a good introduction paragraph
    paragraphs = text.split("\n\n")
    intro_paragraphs = []
    
    # Look for paragraphs that are likely to be introductory
    for p in paragraphs[:5]:  # Check first 5 paragraphs
        # Skip very short paragraphs
        if len(p.strip()) < 100:
            continue
            
        # Skip paragraphs with lots of numbers/dates/references
        if len(re.findall(r'\d+', p)) > 10:
            continue
            
        # Skip paragraphs that seem to be about irrelevant topics
        skip_phrases = ["copyright", "disclaimer", "terms of use", "privacy policy"]
        if any(phrase in p.lower() for phrase in skip_phrases):
            continue
            
        intro_paragraphs.append(p.strip())
        
        # We need just 1-2 good paragraphs
        if len(intro_paragraphs) >= 2:
            break
    
    if intro_paragraphs:
        # Combine intro paragraphs
        description = " ".join(intro_paragraphs)
        
        # Limit to a reasonable length
        if len(description) > 500:
            description = description[:497] + "..."
            
        return description
    
    # If we couldn't extract a good description, return the fallback
    return fallback_description