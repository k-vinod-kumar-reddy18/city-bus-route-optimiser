import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

with (DATA_DIR / "bus_stops.json").open(encoding="utf-8") as file:
    _stops_document = json.load(file)
with (DATA_DIR / "bus_routes.json").open(encoding="utf-8") as file:
    _routes_document = json.load(file)

STOPS = _stops_document["stops"]
ROUTE_RECORDS = _routes_document["routes"]
STOP_BY_ID = {stop["id"]: stop for stop in STOPS}
STOP_BY_NAME = {stop["name"]: stop for stop in STOPS}
BUS_STOPS = [stop["name"] for stop in STOPS]
BUS_ROUTES = [
    (
        STOP_BY_ID[route["from"]]["name"],
        STOP_BY_ID[route["to"]]["name"],
        float(route["distance_km"]),
    )
    for route in ROUTE_RECORDS
]
DATASET_METADATA = {
    "stops": _stops_document["metadata"],
    "routes": _routes_document["metadata"],
}
