import os

BASE_FARE_RUPEES = float(os.getenv("BUS_FARE_BASE_RUPEES", "5.00"))
PER_KM_RATE_RUPEES = float(os.getenv("BUS_FARE_PER_KM_RUPEES", "2.50"))
FARE_LABEL = "Illustrative estimate — not an official BMTC ticket fare"

if BASE_FARE_RUPEES < 0 or PER_KM_RATE_RUPEES < 0:
    raise ValueError("Fare rates must be non-negative.")


def estimate_fare(distance_km):
    distance_charge = round(distance_km * PER_KM_RATE_RUPEES, 2)
    return {
        "estimate_rupees": round(BASE_FARE_RUPEES + distance_charge, 2),
        "base_fare_rupees": BASE_FARE_RUPEES,
        "distance_charge_rupees": distance_charge,
        "distance_km": round(distance_km, 2),
        "base_rate_rupees": BASE_FARE_RUPEES,
        "per_km_rate_rupees": PER_KM_RATE_RUPEES,
        "label": FARE_LABEL,
        "formula": "base fare + (route distance in km × configurable per-km rate)",
    }
