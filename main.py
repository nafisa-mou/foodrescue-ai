from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timedelta, timezone
from safer_match import Donation, Receiver, Volunteer, run_safer_match
from db import supabase

app = FastAPI(title="FoodRescue AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DonationInput(BaseModel):
    id: str
    donor_name: str
    food_category: str
    quantity: int
    hours_since_prepared: float = 1.0
    hours_until_deadline: float = 2.0
    storage_type: str = "hot_held"
    donor_declared_safe: bool = True
    has_spoilage_signs: bool = False
    lat: float = 23.7461
    lng: float = 90.3742

@app.get("/")
def root():
    return {"message": "FoodRescue AI Backend is running!", "engine": "SAFER-Match"}

@app.get("/donations")
def list_donations():
    res = supabase.table("donations").select("*").order("created_at", desc=True).limit(10).execute()
    return {"donations": res.data}

@app.post("/matches/demo")
def run_demo_match(donation_in: DonationInput):
    now = datetime.now()
    now_utc = datetime.now(timezone.utc)

    donation = Donation(
        id=donation_in.id,
        donor_name=donation_in.donor_name,
        food_category=donation_in.food_category,
        quantity=donation_in.quantity,
        prepared_at=now - timedelta(hours=donation_in.hours_since_prepared),
        pickup_deadline=now + timedelta(hours=donation_in.hours_until_deadline),
        storage_type=donation_in.storage_type,
        donor_declared_safe=donation_in.donor_declared_safe,
        has_spoilage_signs=donation_in.has_spoilage_signs,
        lat=donation_in.lat,
        lng=donation_in.lng
    )

    receivers = [
        Receiver("NGO-A", "Community Kitchen A", True, ["cooked_meal", "bakery"], 30, 40, now + timedelta(hours=1), 23.7510, 90.3800),
        Receiver("NGO-B", "Community Kitchen B", True, ["cooked_meal", "packaged"], 20, 30, now + timedelta(hours=1.5), 23.7400, 90.3900),
        Receiver("NGO-C", "Organization C", True, ["cooked_meal"], 50, 50, now + timedelta(hours=4), 23.7300, 90.4100),
    ]
    volunteers = [
        Volunteer("VOL-1", "Volunteer 1", True, 60)
    ]

    result = run_safer_match(donation, receivers, volunteers)

    # Save donation & safety check to Supabase
    try:
        saved_donation = supabase.table("donations").insert({
            "title": f"{donation_in.donor_name} - {donation_in.food_category}",
            "category": donation_in.food_category,
            "quantity": donation_in.quantity,
            "prepared_at": (now_utc - timedelta(hours=donation_in.hours_since_prepared)).isoformat(),
            "pickup_deadline": (now_utc + timedelta(hours=donation_in.hours_until_deadline)).isoformat(),
            "storage_type": donation_in.storage_type,
            "donor_declared_safe": donation_in.donor_declared_safe,
            "has_spoilage_signs": donation_in.has_spoilage_signs,
            "status": result["status"]
        }).execute()

        if saved_donation.data:
            db_id = saved_donation.data[0]["id"]
            supabase.table("safety_checks").insert({
                "donation_id": db_id,
                "check_status": result["status"],
                "reason": result.get("reason", "Passed safety screening and matched.")
            }).execute()
            result["saved_to_db"] = True
            result["db_donation_id"] = db_id
    except Exception as e:
        result["saved_to_db"] = False
        result["db_error"] = str(e)

    return result
