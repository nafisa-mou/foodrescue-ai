# 🍽️ FoodRescue AI — SAFER-Match Engine

**Rescue Food. Reduce Waste. Feed Communities.**

FoodRescue AI is an AI-powered surplus food rescue and redistribution platform designed to prevent edible food waste while enforcing strict food safety checks. Built with **FastAPI**, **Supabase (PostgreSQL & Auth)**, **HTML/Tailwind CSS/JavaScript**, and **Leaflet.js**.

## Key Features

- **SAFER-Match Core Engine (`safer_match.py`):**
  - **Safety & Completeness Gate:** Automatically screens out food with visible spoilage signs, expired pickup deadlines, or unknown storage histories (`HUMAN_REVIEW` / `REJECTED`).
  - **Multi-Factor Scoring:** Ranks verified NGOs based on urgency, need, quantity fit, travel distance, and capacity with **partial allocation** support.
  - **Explainable Matching:** Generates clear *"Why this match?"* reasoning for every recommendation.
- **Real Authentication (Supabase Auth):** Email/Password Login & Register with role selection.
- **4-Role Interactive Dashboard (`index.html`):** Donor, NGO Receiver (Accept/Decline), Volunteer (Interactive Leaflet Map + Handover Confirmation), and Admin (Human Review Queue + Live Impact Dashboard).
- **Bilingual Support:** One-click **English ↔ বাংলা** language switcher.
- **Algorithm Comparison Proof (`compare_algorithms.py`):** Benchmarks **SAFER-Match** against **FCFS** and **Nearest Receiver** baselines.

## Experimental Comparison (`compare_algorithms.py`)

| Algorithm | Allocation Result | Safety / Deadline Check |
| :--- | :--- | :--- |
| **FCFS (Baseline)** | Organization C (50 portions) | ❌ Missed Deadline |
| **Nearest Receiver (Baseline)** | Kitchen A (30), Kitchen B (20) | ⚠️ No safety gate or explainability |
| **SAFER-Match (Proposed)** | Kitchen A (30, Score 0.727), Kitchen B (20, Score 0.669) | ✅ Excluded late Org C + Explainable |

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Database & Auth:** Supabase (PostgreSQL + Auth)
- **Frontend:** HTML5, Tailwind CSS, JavaScript, Leaflet.js (OpenStreetMap)

## Local Setup

1. Clone the repository: `git clone https://github.com/nafisa-mou/foodrescue-ai.git`
2. Install dependencies: `pip install fastapi uvicorn supabase python-dotenv`
3. Create a `.env` file with `SUPABASE_URL` and `SUPABASE_KEY`
4. Run backend: `uvicorn main:app --reload`
5. Open `index.html` in your browser.