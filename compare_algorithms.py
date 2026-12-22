from datetime import datetime, timedelta
from safer_match import Donation, Receiver, Volunteer, approx_distance, run_safer_match

def run_nearest_receiver(donation, receivers):
    feasible = [
        r for r in receivers
        if r.verified and donation.food_category in r.accepted_categories
        and r.can_pickup_before <= donation.pickup_deadline
    ]
    feasible.sort(key=lambda r: approx_distance(donation.lat, donation.lng, r.lat, r.lng))
    remaining = donation.quantity
    alloc = []
    for r in feasible:
        if remaining <= 0:
            break
        q = min(remaining, r.needed_quantity, r.capacity)
        if q > 0:
            alloc.append((r.name, q, approx_distance(donation.lat, donation.lng, r.lat, r.lng)))
            remaining -= q
    return alloc

def run_fcfs(donation, receivers):
    # First-Come-First-Served: takes receivers in list order without checking deadline/distance
    remaining = donation.quantity
    alloc = []
    for r in receivers:
        if remaining <= 0:
            break
        if r.verified and donation.food_category in r.accepted_categories:
            q = min(remaining, r.needed_quantity, r.capacity)
            if q > 0:
                late = r.can_pickup_before > donation.pickup_deadline
                alloc.append((r.name, q, late))
                remaining -= q
    return alloc

if __name__ == "__main__":
    now = datetime.now()
    donation = Donation(
        id="DON-TEST",
        donor_name="Demo Restaurant A",
        food_category="cooked_meal",
        quantity=50,
        prepared_at=now - timedelta(hours=1),
        pickup_deadline=now + timedelta(hours=2),
        storage_type="hot_held",
        donor_declared_safe=True,
        has_spoilage_signs=False,
        lat=23.7461, lng=90.3742
    )

    receivers = [
        Receiver("NGO-C", "Organization C (Late)", True, ["cooked_meal"], 50, 50, now + timedelta(hours=4), 23.7480, 90.3760),
        Receiver("NGO-A", "Community Kitchen A", True, ["cooked_meal"], 30, 40, now + timedelta(hours=1), 23.7510, 90.3800),
        Receiver("NGO-B", "Community Kitchen B", True, ["cooked_meal"], 20, 30, now + timedelta(hours=1.5), 23.7400, 90.3900),
    ]
    volunteers = [Volunteer("VOL-1", "Volunteer 1", True, 60)]

    print("=== 1. Baseline: FCFS (First-Come-First-Served) ===")
    fcfs_res = run_fcfs(donation, receivers)
    for name, q, late in fcfs_res:
        status = "MISSED DEADLINE!" if late else "On Time"
        print(f"  - {name}: {q} portions ({status})")

    print("\n=== 2. Baseline: Nearest Receiver ===")
    near_res = run_nearest_receiver(donation, receivers)
    for name, q, dist in near_res:
        print(f"  - {name}: {q} portions (Dist: {dist:.2f} km)")

    print("\n=== 3. Proposed: SAFER-Match ===")
    safer_res = run_safer_match(donation, receivers, volunteers)
    for m in safer_res["matches"]:
        print(f"  - {m['receiver_name']}: {m['allocated_quantity']} portions (Score: {m['score']}, Dist: {m['distance_km']} km)")
    for ex in safer_res["excluded"]:
        print(f"  [EXCLUDED] {ex['receiver']}: {ex['reason']}")