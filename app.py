# -*- coding: utf-8 -*-
"""
WanderAI — IBM Watsonx.ai Powered Travel Planner
Flask Backend: app.py
"""

import os
import json
import time
import requests
from pathlib import Path
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from dotenv import load_dotenv

from agent_instructions import build_system_prompt, AGENT_INSTRUCTIONS

# ─────────────────────────────────────────────────────────────────────────────
# Load environment variables — use absolute path so it always finds .env
# ─────────────────────────────────────────────────────────────────────────────
_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "wander-ai-secret-2024")
CORS(app)

# ─────────────────────────────────────────────────────────────────────────────
# Watsonx.ai Configuration
# ─────────────────────────────────────────────────────────────────────────────
IBM_API_KEY        = os.getenv("IBM_API_KEY")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID")
WATSONX_URL        = os.getenv("WATSONX_URL", "https://au-syd.ml.cloud.ibm.com")
WATSONX_MODEL_ID   = os.getenv("WATSONX_MODEL_ID", "meta-llama/llama-3-3-70b-instruct")
WEATHER_API_KEY    = os.getenv("WEATHER_API_KEY")

# Debug: confirm values loaded (safe — only shows partial key)
print(f"[Config] URL   : {WATSONX_URL}")
print(f"[Config] Model : {WATSONX_MODEL_ID}")
print(f"[Config] Project: {WATSONX_PROJECT_ID}")
print(f"[Config] Key   : {(IBM_API_KEY or '')[:8]}...")

# ─────────────────────────────────────────────────────────────────────────────
# IAM Token Cache  (avoids re-fetching token on every request)
# ─────────────────────────────────────────────────────────────────────────────
_iam_token: str = ""
_iam_expiry: float = 0.0

def get_iam_token() -> str:
    """Return a valid IAM bearer token, refreshing when expired."""
    global _iam_token, _iam_expiry
    if _iam_token and time.time() < _iam_expiry - 60:
        return _iam_token
    if not IBM_API_KEY:
        raise ValueError("IBM_API_KEY must be set in .env")
    resp = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey": IBM_API_KEY,
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    _iam_token  = data["access_token"]
    _iam_expiry = time.time() + data.get("expires_in", 3600)
    return _iam_token


def call_watsonx(prompt: str, max_new_tokens: int = 3000) -> str:
    """Call Watsonx.ai text generation REST API directly."""
    if not WATSONX_PROJECT_ID:
        raise ValueError("WATSONX_PROJECT_ID must be set in .env")
    token    = get_iam_token()
    endpoint = f"{WATSONX_URL}/ml/v1/text/generation?version=2023-05-29"
    payload  = {
        "model_id":   WATSONX_MODEL_ID,
        "input":      prompt,
        "parameters": {
            "decoding_method":   "greedy",
            "max_new_tokens":    max_new_tokens,
            "min_new_tokens":    20,
            "repetition_penalty": 1.1,
        },
        "project_id": WATSONX_PROJECT_ID,
    }
    resp = requests.post(
        endpoint,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type":  "application/json",
        },
        json=payload,
        timeout=120,
    )
    resp.raise_for_status()
    result = resp.json()
    return result["results"][0]["generated_text"].strip()


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Build Granite chat prompt
# ─────────────────────────────────────────────────────────────────────────────
def build_granite_prompt(system_prompt: str, conversation_history: list, user_message: str) -> str:
    """Format prompt — supports both Granite and Llama 3 instruct format."""
    model_id = WATSONX_MODEL_ID or ""
    if "llama" in model_id.lower():
        # Llama 3 chat format
        prompt = "<|begin_of_text|>"
        prompt += f"<|start_header_id|>system<|end_header_id|>\n{system_prompt}<|eot_id|>"
        for msg in conversation_history[-8:]:
            role    = msg.get("role", "user")
            content = msg.get("content", "")
            prompt += f"<|start_header_id|>{role}<|end_header_id|>\n{content}<|eot_id|>"
        prompt += f"<|start_header_id|>user<|end_header_id|>\n{user_message}<|eot_id|>"
        prompt += "<|start_header_id|>assistant<|end_header_id|>\n"
    else:
        # Granite instruct format
        prompt = f"<|system|>\n{system_prompt}\n"
        for msg in conversation_history[-8:]:
            role    = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                prompt += f"<|user|>\n{content}\n"
            elif role == "assistant":
                prompt += f"<|assistant|>\n{content}\n"
        prompt += f"<|user|>\n{user_message}\n<|assistant|>\n"
    return prompt


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Fetch weather from OpenWeatherMap (optional)
# ─────────────────────────────────────────────────────────────────────────────
def get_weather(city: str) -> dict:
    """Fetch current weather for a city. Returns empty dict if API key not set."""
    if not WEATHER_API_KEY or WEATHER_API_KEY == "your_openweathermap_api_key_here":
        return {}
    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?q={city}&appid={WEATHER_API_KEY}&units=metric"
        )
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            return {
                "city": data.get("name", city),
                "temp_c": data["main"]["temp"],
                "feels_like": data["main"]["feels_like"],
                "humidity": data["main"]["humidity"],
                "description": data["weather"][0]["description"].title(),
                "icon": data["weather"][0]["icon"],
            }
    except Exception:
        pass
    return {}


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Generate AI response via Watsonx
# ─────────────────────────────────────────────────────────────────────────────
def generate_ai_response(user_message: str, trip_context: dict, history: list) -> str:
    """Build prompt and call Watsonx REST API."""
    try:
        system_prompt = build_system_prompt(trip_context)
        full_prompt   = build_granite_prompt(system_prompt, history, user_message)
        result        = call_watsonx(full_prompt)
        return result if result else "I apologize, I could not generate a response. Please try again."
    except ValueError as e:
        return (
            f"**Configuration Error**: {str(e)}\n\n"
            "Please ensure your `.env` file has valid `IBM_API_KEY` and `WATSONX_PROJECT_ID`."
        )
    except Exception as e:
        return (
            f"**Service Error**: Unable to reach Watsonx.ai.\n\n"
            f"Reason: {str(e)}\n\n"
            "Please check your API credentials and network connection."
        )


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main application page."""
    return render_template(
        "index.html",
        agent_name=AGENT_INSTRUCTIONS["agent_name"],
        agent_tagline=AGENT_INSTRUCTIONS["agent_tagline"],
        specialization=AGENT_INSTRUCTIONS["primary_specialization"],
    )


@app.route("/api/chat", methods=["POST"])
def chat():
    """Main chat endpoint — receives user message, returns AI response."""
    data = request.get_json(force=True)
    user_message   = data.get("message", "").strip()
    trip_context   = data.get("trip_context", {})
    history        = data.get("history", [])

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Optionally enrich with weather data
    weather_info = {}
    destination = trip_context.get("destination", "")
    if destination:
        weather_info = get_weather(destination)
        if weather_info:
            trip_context["weather_note"] = (
                f"Current weather in {weather_info['city']}: "
                f"{weather_info['description']}, {weather_info['temp_c']}°C, "
                f"Humidity {weather_info['humidity']}%"
            )

    ai_response = generate_ai_response(user_message, trip_context, history)

    return jsonify({
        "response": ai_response,
        "weather": weather_info,
        "timestamp": datetime.now().isoformat(),
    })


@app.route("/api/generate-itinerary", methods=["POST"])
def generate_itinerary():
    """Generate a full day-by-day itinerary."""
    data = request.get_json(force=True)
    destination  = data.get("destination", "").strip()
    duration     = data.get("duration", 5)
    budget       = data.get("budget", "moderate")
    travelers    = data.get("travelers", 1)
    style        = data.get("style", AGENT_INSTRUCTIONS["primary_specialization"])
    start_date   = data.get("start_date", "")
    special_reqs = data.get("special_requirements", "")
    group_type   = data.get("group_type", "solo")  # solo | couple | family | friends

    if not destination:
        return jsonify({"error": "Destination is required"}), 400

    trip_context = {
        "destination": destination,
        "duration": duration,
        "budget": budget,
        "travelers": travelers,
        "style": style,
        "start_date": start_date,
        "notes": special_reqs,
        "group_type": group_type,
    }

    prompt = (
        f"Generate a complete {duration}-day travel itinerary for {destination}. "
        f"Trip details:\n"
        f"- Group: {travelers} {group_type} traveler(s)\n"
        f"- Budget: {budget}\n"
        f"- Style: {style}\n"
        f"- Start Date: {start_date if start_date else 'flexible'}\n"
        f"- Special Requirements: {special_reqs if special_reqs else 'none'}\n\n"
        f"Please provide:\n"
        f"1. Day-by-day itinerary (Morning/Afternoon/Evening for each day)\n"
        f"2. Recommended accommodation options\n"
        f"3. Transport tips\n"
        f"4. Must-try local foods (🌿 vegetarian options highlighted)\n"
        f"5. Estimated daily budget in ₹ (INR)\n"
        f"6. Insider local tips\n"
        f"7. Important safety notes"
    )

    response = generate_ai_response(prompt, trip_context, [])
    weather = get_weather(destination)

    return jsonify({
        "itinerary": response,
        "destination": destination,
        "duration": duration,
        "weather": weather,
        "generated_at": datetime.now().isoformat(),
    })


@app.route("/api/calculate-budget", methods=["POST"])
def calculate_budget():
    """Generate a detailed budget breakdown."""
    data = request.get_json(force=True)
    destination = data.get("destination", "").strip()
    duration    = data.get("duration", 5)
    travelers   = data.get("travelers", 1)
    style       = data.get("style", "budget")
    from_city   = data.get("from_city", "Delhi")
    group_type  = data.get("group_type", "solo")

    if not destination:
        return jsonify({"error": "Destination is required"}), 400

    trip_context = {
        "destination": destination,
        "duration": duration,
        "travelers": travelers,
        "style": style,
    }

    prompt = (
        f"Create a detailed budget breakdown for a {duration}-day trip to {destination} "
        f"for {travelers} {group_type} traveler(s) traveling from {from_city}, India.\n\n"
        f"Provide:\n"
        f"1. Budget comparison table (Budget / Mid-range / Luxury tiers)\n"
        f"2. Breakdown per category (flights, hotel, food, activities, transport, shopping, insurance, visa)\n"
        f"3. Per-person cost AND total group cost\n"
        f"4. Money-saving tips specific to Indian travelers\n"
        f"5. Best forex/payment options (Niyo, Wise, forex card)\n"
        f"6. Total estimated cost in ₹ (INR) with 10% buffer\n"
        f"All amounts in ₹ (INR) primarily."
    )

    response = generate_ai_response(prompt, trip_context, [])

    return jsonify({
        "budget_plan": response,
        "destination": destination,
        "duration": duration,
        "travelers": travelers,
        "generated_at": datetime.now().isoformat(),
    })


@app.route("/api/group-planner", methods=["POST"])
def group_planner():
    """Plan a group or family trip."""
    data = request.get_json(force=True)
    destination = data.get("destination", "").strip()
    group_size  = data.get("group_size", 4)
    group_type  = data.get("group_type", "family")  # family | friends | corporate
    adults      = data.get("adults", 2)
    children    = data.get("children", 0)
    elderly     = data.get("elderly", 0)
    duration    = data.get("duration", 5)
    budget_per_person = data.get("budget_per_person", 20000)
    special_needs = data.get("special_needs", "")

    if not destination:
        return jsonify({"error": "Destination is required"}), 400

    trip_context = {
        "destination": destination,
        "duration": duration,
        "travelers": group_size,
        "style": "family" if group_type == "family" else "balanced",
        "notes": f"{group_type} trip, {adults} adults, {children} children, {elderly} elderly",
    }

    prompt = (
        f"Plan a {duration}-day {group_type} trip to {destination} for:\n"
        f"- Total group: {group_size} people\n"
        f"- Adults: {adults}, Children: {children}, Elderly: {elderly}\n"
        f"- Budget per person: ₹{budget_per_person:,}\n"
        f"- Special needs: {special_needs if special_needs else 'none'}\n\n"
        f"Please include:\n"
        f"1. Group-friendly accommodation (villas, family resorts, group discounts)\n"
        f"2. Activities suitable for all age groups (kids, adults, elderly)\n"
        f"3. Child-free entry attractions and discounts\n"
        f"4. Accessibility considerations for elderly members\n"
        f"5. Vegetarian and dietary-diverse restaurant options 🌿\n"
        f"6. Group transport recommendations\n"
        f"7. Cost split per person breakdown in ₹\n"
        f"8. Emergency contacts and medical facilities nearby\n"
        f"9. Group coordination tips"
    )

    response = generate_ai_response(prompt, trip_context, [])
    weather = get_weather(destination)

    return jsonify({
        "group_plan": response,
        "destination": destination,
        "group_size": group_size,
        "weather": weather,
        "generated_at": datetime.now().isoformat(),
    })


@app.route("/api/destinations", methods=["GET"])
def popular_destinations():
    """Return popular destinations for the UI."""
    indian_prefs = AGENT_INSTRUCTIONS["indian_traveler_preferences"]
    return jsonify({
        "domestic": indian_prefs["top_domestic_destinations"],
        "international_visa_friendly": indian_prefs["visa_friendly_countries"],
        "budget_routes": indian_prefs["budget_friendly_routes"],
    })


@app.route("/api/weather", methods=["GET"])
def weather_api():
    """Proxy weather data for a given city."""
    city = request.args.get("city", "")
    if not city:
        return jsonify({"error": "City parameter required"}), 400
    weather = get_weather(city)
    if not weather:
        return jsonify({"message": "Weather data unavailable (API key not configured)"}), 200
    return jsonify(weather)


@app.route("/api/agent-info", methods=["GET"])
def agent_info():
    """Return agent configuration info for the frontend."""
    cfg = AGENT_INSTRUCTIONS
    return jsonify({
        "name": cfg["agent_name"],
        "tagline": cfg["agent_tagline"],
        "specialization": cfg["primary_specialization"],
        "tone": cfg["tone"],
        "model": WATSONX_MODEL_ID,
    })


@app.route("/health")
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "ok",
        "agent": AGENT_INSTRUCTIONS["agent_name"],
        "model": WATSONX_MODEL_ID,
        "timestamp": datetime.now().isoformat(),
    })


# ─────────────────────────────────────────────────────────────────────────────
# Run
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    # Use UTF-8 for stdout so emoji prints correctly on all terminals
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_ENV", "development") == "development"
    name    = AGENT_INSTRUCTIONS["agent_name"]
    tagline = AGENT_INSTRUCTIONS["agent_tagline"]
    print(f"\n[WanderAI] {name} -- {tagline}")
    print(f"[Model]    {WATSONX_MODEL_ID}")
    print(f"[Server]   http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
