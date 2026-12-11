from alternative_routes import k_shortest_loopless_paths
from algorithms import bfs_route_trace, dijkstra_route_trace
from bus_data import (
    BUS_ROUTES,
    BUS_STOPS,
    DATASET_METADATA,
    ROUTE_RECORDS,
    STOPS,
)
from fare_calculator import estimate_fare


class InvalidRouteRequest(ValueError):
    pass


class RouteUnavailable(ValueError):
    pass


def validate_route(source, destination):
    if source not in BUS_STOPS:
        raise InvalidRouteRequest(f"'{source}' is not an available bus stop.")
    if destination not in BUS_STOPS:
        raise InvalidRouteRequest(f"'{destination}' is not an available bus stop.")
    if source == destination:
        raise InvalidRouteRequest("Source and destination must be different stops.")


def get_stops(query=None):
    normalized_query = (query or "").strip().casefold()
    return [
        stop
        for stop in STOPS
        if not normalized_query or normalized_query in stop["name"].casefold()
    ]


def _route_or_404(route):
    if route is None:
        raise RouteUnavailable("No route found between these stops.")
    return route


def get_bfs_route(source, destination):
    validate_route(source, destination)
    return _route_or_404(bfs_route_trace(BUS_ROUTES, source, destination))


def get_dijkstra_route(source, destination):
    validate_route(source, destination)
    return _route_or_404(dijkstra_route_trace(BUS_ROUTES, source, destination))


def get_comparison(source, destination):
    bfs = get_bfs_route(source, destination)
    dijkstra = get_dijkstra_route(source, destination)
    return {
        "bfs": bfs,
        "dijkstra": dijkstra,
        "metrics": {
            "bfs_distance_efficiency_percent": round(
                100 * dijkstra["distance"] / bfs["distance"], 1
            ),
            "dijkstra_stop_efficiency_percent": round(
                100 * bfs["edges"] / dijkstra["edges"], 1
            ),
        },
        "explanation": (
            "BFS minimizes the number of edges (connections); Dijkstra minimizes "
            "the sum of non-negative distance weights."
        ),
    }


def get_alternative_routes(source, destination, limit=5):
    validate_route(source, destination)
    paths = k_shortest_loopless_paths(BUS_ROUTES, source, destination, limit)
    if not paths:
        raise RouteUnavailable("No route found between these stops.")

    by_distance = sorted(
        range(len(paths)),
        key=lambda index: (paths[index][1], len(paths[index][0]) - 1, paths[index][0]),
    )
    by_stops = sorted(
        range(len(paths)),
        key=lambda index: (len(paths[index][0]) - 1, paths[index][1], paths[index][0]),
    )
    distance_ranks = {index: rank for rank, index in enumerate(by_distance, start=1)}
    stop_ranks = {index: rank for rank, index in enumerate(by_stops, start=1)}

    results = []
    for index in by_distance:
        path, distance = paths[index]
        edges = len(path) - 1
        results.append(
            {
                "route_id": f"route-{index + 1}",
                "path": path,
                "edges": edges,
                "stop_count": len(path),
                "distance": round(distance, 2),
                "fare": estimate_fare(distance),
                "rank_by_distance": distance_ranks[index],
                "rank_by_stops": stop_ranks[index],
                "is_shortest_distance": distance_ranks[index] == 1,
                "is_minimum_stops": stop_ranks[index] == 1,
            }
        )
    return results


def get_fare_estimates(source, destination, limit=5):
    return get_alternative_routes(source, destination, limit)


def get_graph():
    nodes = []
    for stop in STOPS:
        osm = stop.get("osm") or {}
        nodes.append(
            {
                "id": stop["id"],
                "label": stop["name"],
                "latitude": stop.get("latitude"),
                "longitude": stop.get("longitude"),
                "location_note": osm.get("location_note"),
            }
        )

    edges = []
    for record in ROUTE_RECORDS:
        source_id = record["from"]
        target_id = record["to"]
        edge_id = "--".join(sorted((source_id, target_id)))
        edges.append(
            {
                "id": edge_id,
                "source": source_id,
                "target": target_id,
                "distance_km": float(record["distance_km"]),
                "route_number": record.get("route_number"),
            }
        )
    return {
        "nodes": nodes,
        "edges": edges,
        "metadata": DATASET_METADATA,
    }
