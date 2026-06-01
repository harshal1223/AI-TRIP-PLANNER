from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime

@dataclass
class Destination:
    name: str
    country: str
    description: str
    image_url: str
    latitude: float
    longitude: float

@dataclass
class PointOfInterest:
    name: str
    category: str
    description: str
    latitude: float
    longitude: float
    address: Optional[str] = None
    rating: Optional[float] = None

@dataclass
class Location:
    name: str
    country: str
    region: str
    latitude: float
    longitude: float

@dataclass
class Weather:
    date: str
    max_temp_c: float
    min_temp_c: float
    avg_temp_c: float
    condition: str
    icon: str

@dataclass
class Venue:
    name: str
    category: str
    address: str
    rating: Optional[float]
    description: str
    latitude: float
    longitude: float

@dataclass
class TravelTip:
    category: str
    tip: str
    importance: int = 1

@dataclass
class TripDay:
    day: int
    date: str
    theme: str
    weather: Weather
    morning_activity: Optional[PointOfInterest]
    afternoon_activity: Optional[PointOfInterest]
    evening_activity: Optional[PointOfInterest]
    day_notes: str

@dataclass
class Trip:
    destination: Destination
    start_date: str
    end_date: str
    days: List[TripDay]
    points_of_interest: List[PointOfInterest]
    weather_forecast: List[Weather]
    travel_tips: List[TravelTip]
    trip_summary: str
    packing_suggestions: List[str]
    estimated_budget: str
