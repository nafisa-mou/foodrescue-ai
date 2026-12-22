from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Dict, Optional

# 1. Data Models
@dataclass
class Donation:
    id: str
    donor_name: str
    food_category: str          # যেমন: "cooked_meal", "bakery", "packaged"
    quantity: int
    prepared_at: datetime
    pickup_deadline: datetime
    storage_type: str           # "refrigerated", "hot_held", "ambient", "unknown"
    donor_declared_safe: bool
    has_spoilage_signs: bool
    lat: float
    lng: float

@dataclass
class Receiver:
    id: str
    name: str
    verified: bool
    accepted_categories: List[str]
    needed_quantity: int
    capacity: int
    can_pickup_before: datetime
    lat: float
    lng: float

@dataclass
class Volunteer:
    id: str
    name: str
    available: bool
    carrying_capacity: int

# 2. Step A: Safety & Completeness Gate
def safety_screen(donation: Donation) -> Dict[str, str]:
    now = datetime.now()
    if donation.has_spoilage_signs:
        return {"status": "REJECTED", "reason": "Visible spoilage reported."}
    if donation.pickup_deadline <= now:
        return {"status": "REJECTED", "reason": "Pickup deadline has passed."}
    if not donation.donor_declared_safe:
        return {"status": "PENDING_REVIEW", "reason": "Missing donor safety declaration."}
    if donation.food_category == "cooked_meal" and donation.storage_type == "unknown":
        return {"status": "HUMAN_REVIEW", "reason": "Unknown storage history for perishable cooked food."}
    return {"status": "ELIGIBLE", "reason": "Meets preliminary completeness and safety rules."}

# 3. Simple Distance Helper (MVP: Euclidean approximation)
def approx_distance(lat1, lng1, lat2, lng2) -> float:
    return ((lat1 - lat2) ** 2 + (lng1 - lng2) ** 2) ** 0.5 * 111  # approx km

# 4. Step B, C & D: SAFER-Match Engine
def run_safer_match(
    donation: Donation,
    receivers: List[Receiver],
    volunteers: List[Volunteer]
) -> Dict:
    # Step A: Screen listing first
    gate = safety_screen(donation)
    if gate["status"] != "ELIGIBLE":
        return {
            "donation_id": donation.id,
            "status": gate["status"],
            "reason": gate["reason"],
            "matches": []
        }

    # Check volunteer availability
    available_volunteers = [v for v in volunteers if v.available]
    if not available_volunteers:
        return {
            "donation_id": donation.id,
            "status": "NO_VOLUNTEER",
            "reason": "No available volunteers for pickup.",
            "matches": []
        }

    # Step B & C: Filter feasible receivers & score them
    candidates = []
    excluded = []
    total_allowed_time = max(1.0, (donation.pickup_deadline - donation.prepared_at).total_seconds())
    remaining_time = max(0.0, (donation.pickup_deadline - datetime.now()).total_seconds())
    urgency = max(0.0, 1.0 - (remaining_time / total_allowed_time))

    for r in receivers:
        if not r.verified:
            excluded.append({"receiver": r.name, "reason": "Not verified"})
            continue
        if donation.food_category not in r.accepted_categories:
            excluded.append({"receiver": r.name, "reason": "Does not accept this food category"})
            continue
        if r.capacity <= 0 or r.needed_quantity <= 0:
            excluded.append({"receiver": r.name, "reason": "No capacity or current need"})
            continue
        if r.can_pickup_before > donation.pickup_deadline:
            excluded.append({"receiver": r.name, "reason": "Cannot collect before pickup deadline"})
            continue

        dist_km = approx_distance(donation.lat, donation.lng, r.lat, r.lng)
        need_score = min(1.0, r.needed_quantity / donation.quantity)
        qty_fit = min(1.0, donation.quantity / r.capacity)
        travel_score = max(0.0, 1.0 - (dist_km / 20.0))  # 20 km scale for MVP
        cap_score = 1.0  # volunteer available

        # Provisional weights from your proposal
        score = (
            0.25 * urgency +
            0.25 * need_score +
            0.20 * qty_fit +
            0.15 * travel_score +
            0.15 * cap_score
        )

        candidates.append({
            "receiver": r,
            "score": round(score, 3),
            "distance_km": round(dist_km, 2),
            "why": [
                "NGO is verified.",
                f"Accepts '{donation.food_category}'.",
                f"Can pickup before deadline ({donation.pickup_deadline.strftime('%I:%M %p')}).",
                f"Estimated distance: {round(dist_km, 2)} km."
            ]
        })

    # Sort by highest score
    candidates.sort(key=lambda x: x["score"], reverse=True)

    # Step D: Partial Allocation
    remaining_qty = donation.quantity
    allocations = []
    for c in candidates:
        if remaining_qty <= 0:
            break
        r = c["receiver"]
        alloc_qty = min(remaining_qty, r.needed_quantity, r.capacity)
        if alloc_qty > 0:
            allocations.append({
                "receiver_name": r.name,
                "allocated_quantity": alloc_qty,
                "score": c["score"],
                "distance_km": c["distance_km"],
                "why_this_match": c["why"]
            })
            remaining_qty -= alloc_qty

    return {
        "donation_id": donation.id,
        "status": "MATCH_READY",
        "total_allocated": donation.quantity - remaining_qty,
        "unallocated": remaining_qty,
        "matches": allocations,
        "excluded": excluded,
        "requires_human_confirmation": True
    }

# 5. Demo Scenario Test (From your document)
if __name__ == "__main__":
    now = datetime.now()
    demo_donation = Donation(
        id="DON-001",
        donor_name="Demo Restaurant A",
        food_category="cooked_meal",
        quantity=50,
        prepared_at=now - timedelta(hours=1),
        pickup_deadline=now + timedelta(hours=2),
        storage_type="hot_held",
        donor_declared_safe=True,
        has_spoilage_signs=False,
        lat=23.7461, lng=90.3742  # Dhanmondi
    )

    demo_receivers = [
        Receiver("NGO-A", "Community Kitchen A", True, ["cooked_meal"], 30, 40, now + timedelta(hours=1), 23.7510, 90.3800),
        Receiver("NGO-B", "Community Kitchen B", True, ["cooked_meal"], 20, 30, now + timedelta(hours=1.5), 23.7400, 90.3900),
        Receiver("NGO-C", "Organization C", True, ["cooked_meal"], 50, 50, now + timedelta(hours=4), 23.7300, 90.4100),  # Late!
    ]

    demo_volunteers = [
        Volunteer("VOL-1", "Volunteer 1", True, 60)
    ]

    result = run_safer_match(demo_donation, demo_receivers, demo_volunteers)
    print("\n=== SAFER-Match Result ===")
    print(f"Status: {result['status']}")
    print(f"Total Allocated: {result['total_allocated']} / {demo_donation.quantity}")
    print("\nMatches:")
    for m in result["matches"]:
        print(f"  - {m['receiver_name']}: {m['allocated_quantity']} portions (Score: {m['score']}, Dist: {m['distance_km']} km)")
        for reason in m["why_this_match"]:
            print(f"      * {reason}")
    print("\nExcluded:")
    for ex in result["excluded"]:
        print(f"  - {ex['receiver']}: {ex['reason']}")