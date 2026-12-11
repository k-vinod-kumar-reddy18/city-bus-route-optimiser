from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class RouteRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    source: str = Field(min_length=1)
    destination: str = Field(min_length=1)


class BusStop(BaseModel):
    id: str
    name: str
    latitude: float | None = None
    longitude: float | None = None
    osm: dict[str, Any] | None = None


class StopsResponse(BaseModel):
    stops: list[BusStop]
    attribution: str


class TraceStep(BaseModel):
    type: Literal["visit", "explore_edge", "distance_update", "route"]
    node: str | None = None
    from_node: str | None = None
    to_node: str | None = None
    previous_distance: float | None = None
    updated_distance: float | None = None
    path: list[str] | None = None


class DistanceUpdate(BaseModel):
    from_node: str
    to_node: str
    previous_distance: float | None
    updated_distance: float


class RouteResult(BaseModel):
    algorithm: Literal["BFS", "Dijkstra"]
    path: list[str]
    edges: int
    stop_count: int
    distance: float
    time_ms: float
    visited_nodes: list[str]
    visited_count: int
    traversal_order: list[str]
    steps: list[TraceStep]
    distance_updates: list[DistanceUpdate]


class ComparisonMetrics(BaseModel):
    minimum_stop_algorithm: Literal["BFS"] = "BFS"
    shortest_distance_algorithm: Literal["Dijkstra"] = "Dijkstra"
    bfs_distance_efficiency_percent: float
    dijkstra_stop_efficiency_percent: float


class RouteComparison(BaseModel):
    bfs: RouteResult
    dijkstra: RouteResult
    metrics: ComparisonMetrics
    explanation: str


class FareQuote(BaseModel):
    estimate_rupees: float
    base_fare_rupees: float
    distance_charge_rupees: float
    distance_km: float
    base_rate_rupees: float
    per_km_rate_rupees: float
    label: str
    formula: str


class AlternativeRoute(BaseModel):
    route_id: str
    path: list[str]
    edges: int
    stop_count: int
    distance: float
    fare: FareQuote
    rank_by_distance: int
    rank_by_stops: int
    is_shortest_distance: bool
    is_minimum_stops: bool


class AlternativeRoutesResponse(BaseModel):
    source: str
    destination: str
    routes: list[AlternativeRoute]
    requested_count: int


class FareResponse(BaseModel):
    source: str
    destination: str
    fares: list[AlternativeRoute]
    note: str


class GraphNode(BaseModel):
    id: str
    label: str
    latitude: float | None
    longitude: float | None
    location_note: str | None = None


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    distance_km: float
    route_number: str | None = None


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    metadata: dict[str, Any]
