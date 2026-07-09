# WanderAI — IBM Watsonx.ai Travel Planner

> An AI-powered travel planner for Indian travelers built with **Python Flask** and **IBM Watsonx.ai Granite** models.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **AI Chat** | Conversational travel planning via IBM Watsonx.ai Granite |
| 🗺️ **Itinerary Builder** | Day-by-day personalized trip plans with morning/afternoon/evening |
| 💰 **Budget Calculator** | Detailed ₹ INR cost breakdowns across budget/mid/luxury tiers |
| 👨‍👩‍👧 **Group/Family Planner** | Plans for families with kids, elderly, and large friend groups |
| 📊 **Trip Dashboard** | Live context-aware trip summary |
| 🌍 **Destinations Explorer** | Top domestic + visa-friendly international picks for Indians |
| 🌤️ **Live Weather** | Real-time weather for destinations via OpenWeatherMap |
| 🌙 **Dark Mode** | Full dark/light theme toggle |
| 📱 **Mobile First** | Bootstrap 5, responsive layout, mobile bottom nav |
| 🔧 **AGENT_INSTRUCTIONS** | One-file config to customize agent behavior, tone, specialization |

---

## 🏗️ Project Structure

```
travel-planner/
├── app.py                  ← Flask application & API routes
├── agent_instructions.py   ← ✏️  CUSTOMIZE AGENT HERE
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .env                    ← Your secrets (never commit this!)
├── .gitignore
└── templates/
    └── index.html          ← Full frontend (Bootstrap 5, dark mode)
```

---

## 🚀 Quick Start (Local)

### 1. Prerequisites

- Python 3.10 or higher
- An [IBM Cloud account](https://cloud.ibm.com/registration)
- An IBM Watsonx.ai project with a Granite model

### 2. Clone / Download

```bash
git clone <your-repo-url>
cd travel-planner
```

### 3. Create & activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

```bash
# Copy the template
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```dotenv
IBM_API_KEY=your_ibm_cloud_api_key_here
WATSONX_PROJECT_ID=your_watsonx_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_MODEL_ID=ibm/granite-3-8b-instruct
FLASK_SECRET_KEY=some-random-secret-string
WEATHER_API_KEY=your_openweathermap_key_here   # optional
```

### 6. Run the application

```bash
python app.py
```

Open your browser at **http://localhost:5000** 🎉

---

## 🔑 Getting IBM Cloud Credentials

### IBM API Key
1. Go to [IBM Cloud → Manage → Access (IAM) → API Keys](https://cloud.ibm.com/iam/apikeys)
2. Click **Create an IBM Cloud API key**
3. Copy and paste into `IBM_API_KEY` in your `.env`

### Watsonx.ai Project ID
1. Go to [IBM watsonx.ai](https://dataplatform.cloud.ibm.com/wx/home)
2. Create a new project or open an existing one
3. Go to **Manage → General** and copy the **Project ID**
4. Paste into `WATSONX_PROJECT_ID` in your `.env`

### Watsonx.ai URL (Region)
| Region | URL |
|---|---|
| US South (Dallas) | `https://us-south.ml.cloud.ibm.com` |
| EU Germany (Frankfurt) | `https://eu-de.ml.cloud.ibm.com` |
| UK South (London) | `https://eu-gb.ml.cloud.ibm.com` |
| Japan (Tokyo) | `https://jp-tok.ml.cloud.ibm.com` |

### Available Granite Models
| Model ID | Description |
|---|---|
| `ibm/granite-3-8b-instruct` | ✅ Recommended — fast, efficient |
| `ibm/granite-13b-chat-v2` | More verbose, larger context |

---

## 🔧 Customizing the Agent (`agent_instructions.py`)

Open [`agent_instructions.py`](agent_instructions.py) — **no backend code changes needed**.

### Change agent personality / tone
```python
"tone": "enthusiastic",   # friendly | professional | enthusiastic | concise | warm
```

### Switch travel specialization
```python
"primary_specialization": "adventure",   # adventure | budget | luxury | family | solo | balanced
```

### Add/remove domestic destinations
```python
"top_domestic_destinations": [
    "Goa", "Rajasthan", "Kerala", "Ladakh", ...
],
```

### Update visa-friendly countries
```python
"visa_friendly_countries": [
    "Thailand (visa-on-arrival)", "Maldives (on-arrival)", ...
],
```

### Adjust dietary preferences
```python
"dietary_preferences": {
    "highlight_vegetarian": True,
    "highlight_jain_food": True,
    "mention_indian_restaurants_abroad": True,
},
```

### Modify safety rules
```python
"safety_rules": {
    "warn_about_active_travel_advisories": True,
    "always_recommend_travel_insurance": True,
    "flag_scam_prone_tourist_areas": True,
},
```

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Main web application |
| `POST` | `/api/chat` | AI chat conversation |
| `POST` | `/api/generate-itinerary` | Generate day-by-day itinerary |
| `POST` | `/api/calculate-budget` | Generate budget breakdown |
| `POST` | `/api/group-planner` | Plan group/family trip |
| `GET` | `/api/destinations` | Get popular destinations list |
| `GET` | `/api/weather?city=Goa` | Get live weather for a city |
| `GET` | `/api/agent-info` | Agent configuration info |
| `GET` | `/health` | Health check |

### Example: Chat API
```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Plan a 5-day Goa trip for 2 people under ₹40,000",
    "trip_context": {"destination": "Goa", "duration": 5, "travelers": 2},
    "history": []
  }'
```

### Example: Generate Itinerary
```bash
curl -X POST http://localhost:5000/api/generate-itinerary \
  -H "Content-Type: application/json" \
  -d '{
    "destination": "Rajasthan",
    "duration": 7,
    "travelers": 4,
    "group_type": "family",
    "budget": "moderate",
    "style": "culture",
    "start_date": "2025-12-20",
    "special_requirements": "vegetarian only, elderly member"
  }'
```

---

## ☁️ Deployment

### Deploy to IBM Code Engine

```bash
# Install IBM Cloud CLI
# https://cloud.ibm.com/docs/cli

# Login
ibmcloud login --apikey $IBM_API_KEY

# Target resource group
ibmcloud target -g Default -r us-south

# Create Code Engine project
ibmcloud ce project create --name wander-ai

ibmcloud ce project select --name wander-ai

# Deploy as a Code Engine application from source
ibmcloud ce app create \
  --name wander-ai-app \
  --src . \
  --build-strategy buildpacks \
  --env IBM_API_KEY=$IBM_API_KEY \
  --env WATSONX_PROJECT_ID=$WATSONX_PROJECT_ID \
  --env WATSONX_URL=https://us-south.ml.cloud.ibm.com \
  --env WATSONX_MODEL_ID=ibm/granite-3-8b-instruct \
  --env FLASK_SECRET_KEY=your-secret \
  --port 5000
```

### Deploy to Heroku

```bash
# Create Procfile
echo "web: gunicorn app:app --bind 0.0.0.0:\$PORT" > Procfile

heroku create wander-ai-app
heroku config:set IBM_API_KEY=your_key
heroku config:set WATSONX_PROJECT_ID=your_project_id
heroku config:set WATSONX_URL=https://us-south.ml.cloud.ibm.com
heroku config:set WATSONX_MODEL_ID=ibm/granite-3-8b-instruct
heroku config:set FLASK_SECRET_KEY=your-secret
git push heroku main
```

### Deploy with Docker

```dockerfile
# Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:5000", "--workers", "2"]
```

```bash
docker build -t wander-ai .
docker run -p 5000:5000 --env-file .env wander-ai
```

### Deploy to Render / Railway

1. Push your code to GitHub (ensure `.env` is in `.gitignore`)
2. Connect your GitHub repo to [Render](https://render.com) or [Railway](https://railway.app)
3. Set all environment variables in the dashboard
4. Set start command: `gunicorn app:app --bind 0.0.0.0:$PORT`

---

## 🔒 Security Best Practices

- ✅ Never commit `.env` to Git — add to `.gitignore`
- ✅ Rotate IBM API keys regularly
- ✅ Use environment variables for ALL secrets
- ✅ Set `FLASK_ENV=production` in production
- ✅ Use HTTPS in production (Render/Railway handle this automatically)
- ✅ Rate-limit the `/api/chat` endpoint in production

---

## 📦 .gitignore

```gitignore
.env
venv/
__pycache__/
*.pyc
.DS_Store
*.log
```

---

## 📝 License

MIT License — free for personal and commercial use.

---

## 🙏 Built With

- [IBM Watsonx.ai](https://www.ibm.com/products/watsonx-ai) — Granite LLM
- [Python Flask](https://flask.palletsprojects.com/) — Web framework
- [Bootstrap 5](https://getbootstrap.com/) — UI framework
- [OpenWeatherMap API](https://openweathermap.org/api) — Live weather (optional)
