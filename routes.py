import logging
from flask import render_template, request, redirect, url_for, flash, session, jsonify
from datetime import datetime, timedelta
import random

from app import app
from api_services import (
    search_destinations, 
    get_destination_details, 
    get_points_of_interest, 
    get_weather_forecast
)
from enhanced_trip_planner import enhance_itinerary
from models import Trip

@app.route('/')
def index():
    """Render the home page with the trip planning form."""
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    """Handle the search form submission and return initial results."""
    try:
        # Get form data
        destination = request.form.get('destination', '')
        start_date_str = request.form.get('start_date', '')
        end_date_str = request.form.get('end_date', '')
        interests = request.form.getlist('interests')
        
        # Basic validation
        if not destination:
            flash('Please enter a destination', 'danger')
            return redirect(url_for('index'))
            
        # Store search parameters in session
        session['search_params'] = {
            'destination': destination,
            'start_date': start_date_str,
            'end_date': end_date_str,
            'interests': interests
        }
        
        # Search for destinations
        destinations = search_destinations(destination)
        
        if not destinations:
            flash('No destinations found. Please try a different search.', 'warning')
            return redirect(url_for('index'))
            
        # Store destinations in session
        session['destinations'] = destinations
        
        return render_template('results.html', 
                               destinations=destinations, 
                               search_params=session['search_params'])
                               
    except Exception as e:
        logging.error(f"Error in search: {str(e)}")
        flash('An error occurred while searching. Please try again.', 'danger')
        return redirect(url_for('index'))

@app.route('/plan_trip/<destination_name>')
def plan_trip(destination_name):
    """Generate a trip itinerary for the selected destination."""
    try:
        search_params = session.get('search_params', {})
        if not search_params:
            flash('Search parameters not found. Please start a new search.', 'warning')
            return redirect(url_for('index'))
            
        # Get destination details
        destination = get_destination_details(destination_name)
        
        if not destination:
            flash('Destination details not found.', 'warning')
            return redirect(url_for('results'))
            
        # Parse dates
        start_date_str = search_params.get('start_date', '')
        end_date_str = search_params.get('end_date', '')
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError:
            # If dates are invalid, use current date and a 5-day trip
            start_date = datetime.now() + timedelta(days=1)
            end_date = start_date + timedelta(days=5)
            
        # Get points of interest based on user preferences
        interests = search_params.get('interests', [])
        if not interests:
            interests = ['tourist_attraction', 'restaurant', 'museum']
            
        points_of_interest = get_points_of_interest(
            destination.latitude, 
            destination.longitude,
            interests
        )
        
        # Get weather forecast
        weather_forecast = get_weather_forecast(
            destination.latitude, 
            destination.longitude,
            start_date,
            end_date
        )
        
        # Generate enhanced itinerary with all the included features
        trip = enhance_itinerary(
            destination,
            start_date,
            end_date,
            points_of_interest,
            weather_forecast
        )
        
        # Store trip in session (including new fields)
        trip_dict = {
            'destination': vars(trip.destination),
            'start_date': trip.start_date,
            'end_date': trip.end_date,
            'days': [vars(day) for day in trip.days],
            'points_of_interest': [vars(poi) for poi in trip.points_of_interest],
            'weather_forecast': [vars(w) for w in trip.weather_forecast],
            'travel_tips': [vars(tip) for tip in trip.travel_tips],
            'trip_summary': trip.trip_summary,
            'packing_suggestions': trip.packing_suggestions,
            'estimated_budget': trip.estimated_budget
        }
        session['trip'] = trip_dict
        
        return render_template('itinerary.html', trip=trip)
        
    except Exception as e:
        logging.error(f"Error in plan_trip: {str(e)}")
        flash('An error occurred while planning your trip. Please try again.', 'danger')
        return redirect(url_for('index'))

@app.errorhandler(404)
def page_not_found(e):
    """Handle 404 errors."""
    return render_template('index.html', error="Page not found"), 404

@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors."""
    logging.error(f"Server error: {str(e)}")
    return render_template('index.html', error="Server error. Please try again later."), 500
