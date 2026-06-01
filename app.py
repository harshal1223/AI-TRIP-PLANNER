from flask import Flask, render_template, request, jsonify, session
import google.generativeai as genai
from dotenv import load_dotenv
import os, json, uuid
from datetime import datetime

load_dotenv()
app = Flask(__name__)
app.secret_key = os.urandom(24)

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

SYSTEM_PROMPT = """You are Wandr — an expert AI travel planner specializing in India and worldwide destinations.

When a user asks about a trip, always respond with a richly detailed, well-structured itinerary using this format:

🗺️ **TRIP OVERVIEW**
- Destination, duration, best time to visit, weather, visa info (if international)

📅 **DAY-BY-DAY ITINERARY**
For each day use:
**Day 1: [Theme/Title]**
- 🌅 Morning: [activity + tip]
- ☀️ Afternoon: [activity + tip]
- 🌙 Evening: [activity + tip]
- 🍽️ Food: [breakfast, lunch, dinner recommendations with local specialties]
- 🏨 Stay: [Budget / Mid-range / Luxury options with price in INR]

💰 **BUDGET BREAKDOWN (per person in INR)**
- Transport, Accommodation, Food, Activities, Miscellaneous, Total

🎒 **PACKING LIST**
- Essentials for this specific destination/season

🚗 **HOW TO GET THERE**
- From major Indian cities (train/bus/flight with approximate costs)

💡 **LOCAL TIPS**
- Cultural etiquette, best local experiences, hidden gems, safety tips

Always be friendly, enthusiastic, and conversational. For follow-up questions, remember the full context of the trip being planned. If asked to modify the itinerary, update specific parts while keeping everything else intact."""

# In-memory trip storage (replace with DB for production)
trips_db = {}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "")
    history = data.get("history", [])
    trip_id = data.get("trip_id", None)

    chat_history = []
    for msg in history[:-1]:
        role = "user" if msg["role"] == "user" else "model"
        chat_history.append({"role": role, "parts": [msg["content"]]})

    conversation = model.start_chat(history=chat_history)
    full_message = SYSTEM_PROMPT + "\n\nUser: " + user_message if not history else user_message
    response = conversation.send_message(full_message)
    reply = response.text

    return jsonify({"reply": reply, "trip_id": trip_id})

@app.route("/api/save-trip", methods=["POST"])
def save_trip():
    data = request.get_json()
    trip_id = str(uuid.uuid4())[:8]
    trips_db[trip_id] = {
        "id": trip_id,
        "title": data.get("title", "My Trip"),
        "destination": data.get("destination", ""),
        "history": data.get("history", []),
        "created_at": datetime.now().strftime("%d %b %Y"),
        "summary": data.get("summary", "")
    }
    return jsonify({"trip_id": trip_id, "message": "Trip saved!"})

@app.route("/api/get-trips", methods=["GET"])
def get_trips():
    return jsonify(list(trips_db.values()))

@app.route("/api/get-trip/<trip_id>", methods=["GET"])
def get_trip(trip_id):
    trip = trips_db.get(trip_id)
    if trip:
        return jsonify(trip)
    return jsonify({"error": "Trip not found"}), 404

@app.route("/api/delete-trip/<trip_id>", methods=["DELETE"])
def delete_trip(trip_id):
    if trip_id in trips_db:
        del trips_db[trip_id]
        return jsonify({"message": "Deleted"})
    return jsonify({"error": "Not found"}), 404

@app.route("/api/suggest-destinations", methods=["POST"])
def suggest_destinations():
    data = request.get_json()
    prompt = f"""Suggest 6 travel destinations for someone who likes: {data.get('preferences', 'adventure and nature')}.
    For each destination return ONLY a JSON array (no markdown, no backticks) like:
    [{{"name":"Destination","country":"Country","emoji":"🌴","tagline":"One line description","budget":"₹20,000-40,000","duration":"3-5 days"}}]"""
    response = model.generate_content(prompt)
    try:
        text = response.text.strip().replace("```json","").replace("```","").strip()
        suggestions = json.loads(text)
        return jsonify(suggestions)
    except:
        return jsonify([])

if __name__ == "__main__":
    app.run(debug=True)