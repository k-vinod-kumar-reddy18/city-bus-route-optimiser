import argparse
import json
import math
from pathlib import Path

PROJECT_DATA = Path(__file__).resolve().parent / "data"


def _read_document(path):
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file)


def _require_citation(metadata, document_name):
    if not isinstance(metadata, dict):
        raise ValueError(f"{document_name} document must include metadata.")
    for field in ("source", "source_url", "license"):
        if not isinstance(metadata.get(field), str) or not metadata[field].strip():
            raise ValueError(f"{document_name} metadata must include {field!r}.")
    if not metadata["source_url"].startswith(("https://", "http://")):
        raise ValueError(f"{document_name} source_url must be an HTTP(S) URL.")


def validate_documents(stops_document, routes_document):
    if not isinstance(stops_document, dict) or not isinstance(routes_document, dict):
        raise ValueError("Stops and routes files must contain JSON objects.")
    stop_metadata = stops_document.get("metadata", {})
    route_metadata = routes_document.get("metadata", {})
    _require_citation(stop_metadata, "Stops")
    _require_citation(route_metadata, "Routes")
    if route_metadata.get("distance_unit") != "km":
        raise ValueError("Routes metadata must declare distance_unit as 'km'.")

    stops = stops_document.get("stops")
    routes = routes_document.get("routes")
    if not isinstance(stops, list) or not stops:
        raise ValueError("The stops document must contain a non-empty stops array.")
    if not isinstance(routes, list) or not routes:
        raise ValueError("The routes document must contain a non-empty routes array.")

    stop_ids = set()
    stop_names = set()
    for stop in stops:
        if not isinstance(stop, dict):
            raise ValueError("Every stop record must be a JSON object.")
        stop_id = stop.get("id")
        name = stop.get("name")
        latitude = stop.get("latitude")
        longitude = stop.get("longitude")
        if not isinstance(stop_id, str) or not stop_id.strip():
            raise ValueError("Every stop must have a non-empty string id.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Every stop must have a non-empty id and name.")
        if stop_id in stop_ids:
            raise ValueError(f"Duplicate stop id: {stop_id}.")
        if name in stop_names:
            raise ValueError(f"Duplicate stop name: {name}.")
        stop_ids.add(stop_id)
        stop_names.add(name)
        if (
            not isinstance(latitude, (int, float))
            or not math.isfinite(latitude)
            or not -90 <= latitude <= 90
        ):
            raise ValueError(f"Stop {name!r} has an invalid latitude.")
        if (
            not isinstance(longitude, (int, float))
            or not math.isfinite(longitude)
            or not -180 <= longitude <= 180
        ):
            raise ValueError(f"Stop {name!r} has an invalid longitude.")

    seen_edges = set()
    for route in routes:
        if not isinstance(route, dict):
            raise ValueError("Every route record must be a JSON object.")
        start, end = route.get("from"), route.get("to")
        distance = route.get("distance_km")
        if start not in stop_ids or end not in stop_ids:
            raise ValueError(f"Route edge references an unknown stop: {start!r} → {end!r}.")
        if start == end:
            raise ValueError(f"Route edge cannot connect a stop to itself: {start!r}.")
        if (
            not isinstance(distance, (int, float))
            or not math.isfinite(distance)
            or distance <= 0
        ):
            raise ValueError(f"Route edge {start!r} → {end!r} needs a positive distance_km.")
        edge = frozenset((start, end))
        if edge in seen_edges:
            raise ValueError(f"Duplicate undirected route edge: {start!r} ↔ {end!r}.")
        seen_edges.add(edge)


def import_documents(stops_path, routes_path, apply=False):
    stops_document = _read_document(stops_path)
    routes_document = _read_document(routes_path)
    validate_documents(stops_document, routes_document)

    if apply:
        PROJECT_DATA.mkdir(parents=True, exist_ok=True)
        (PROJECT_DATA / "bus_stops.json").write_text(
            json.dumps(stops_document, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (PROJECT_DATA / "bus_routes.json").write_text(
            json.dumps(routes_document, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return len(stops_document["stops"]), len(routes_document["routes"])


def main():
    parser = argparse.ArgumentParser(
        description="Validate cited bus-stop and connection JSON before importing it."
    )
    parser.add_argument("stops_json", help="Path to a cited stops JSON document")
    parser.add_argument("routes_json", help="Path to a cited route-edges JSON document")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Replace data/bus_stops.json and data/bus_routes.json after validation",
    )
    arguments = parser.parse_args()
    stop_count, route_count = import_documents(
        arguments.stops_json,
        arguments.routes_json,
        apply=arguments.apply,
    )
    action = "Imported" if arguments.apply else "Validated"
    print(f"{action} {stop_count} stops and {route_count} connections.")


if __name__ == "__main__":
    main()
