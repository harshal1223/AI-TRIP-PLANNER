from flask import Flask, render_template, request, jsonify, flash
from datetime import datetime
import logging
from app import app
from api_services import search_destinations, get_destination_details, get_points_of_interest, get_weather_forecast

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@app.route("/")
def index():
    return render_template("index.html", now=datetime.now().strftime("%Y-%m-%d"))

@app.route("/search", methods=["POST"])
def search():
    try:
        # Get form data with validation
        destination = request.form.get("destination", "").strip()
        start_date_str = request.form.get("start_date", "").strip()
        end_date_str = request.form.get("end_date", "").strip()
        interests = request.form.getlist("interests")

        # Validate inputs
        if not destination:
            logger.warning("No destination provided")
            return render_template("index.html", error="Please enter a destination.")

        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        except ValueError as e:
            logger.warning(f"Invalid date format: {e}")
            return render_template("index.html", error="Please enter valid dates.")

        if start_date > end_date:
            logger.warning("Start date is after end date")
            return render_template("index.html", error="Start date must be before end date.")

        if not interests:
            logger.warning("No interests selected")
            return render_template("index.html", error="Please select at least one interest.")

        # Search for destinations with detailed logging
        logger.info(f"Searching for destination: {destination}")
        destinations = search_destinations(destination)
        if not destinations:
            logger.warning(f"No destinations found for: {destination}")
            return render_template("index.html", error="No destinations found. Please try a different search.")

        # Get destination details
        logger.info(f"Getting details for: {destinations[0].name}")
        destination_details = get_destination_details(destinations[0].name)
        if not destination_details:
            logger.error(f"Failed to get details for: {destinations[0].name}")
            return render_template("index.html", error="Could not get destination details. Please try again.")

        # Get points of interest with error handling
        logger.info(f"Getting POIs for: {destination_details.name}")
        pois = get_points_of_interest(
            destination_details.latitude,
            destination_details.longitude,
            interests
        )
        if not pois:
            logger.warning(f"No POIs found for: {destination_details.name}")

        # Get weather forecast with error handling
        logger.info(f"Getting weather forecast for: {destination_details.name}")
        weather = get_weather_forecast(
            destination_details.latitude,
            destination_details.longitude,
            start_date,
            end_date
        )
        if not weather:
            logger.warning(f"No weather data for: {destination_details.name}")

        return render_template(
            "results.html",
            destination=destination_details,
            points_of_interest=pois,
            weather=weather,
            start_date=start_date,
            end_date=end_date
        )

    except Exception as e:
        logger.error(f"Error planning trip: {str(e)}", exc_info=True)
        return render_template("index.html", error="An error occurred while searching. Please try again.")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
