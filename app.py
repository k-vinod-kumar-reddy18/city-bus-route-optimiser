from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from bus_data import DATASET_METADATA
from models import (
    AlternativeRoutesResponse,
    BusStop,
    FareResponse,
    GraphResponse,
    RouteComparison,
    RouteRequest,
    RouteResult,
    StopsResponse,
)
from route_service import (
    InvalidRouteRequest,
    RouteUnavailable,
    get_alternative_routes,
    get_bfs_route,
    get_comparison,
    get_dijkstra_route,
    get_fare_estimates,
    get_graph,
    get_stops,
)

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="City Bus Route Optimiser", version="2.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


def _run_route_service(service, route_request):
    try:
        return service(route_request.source, route_request.destination)
    except InvalidRouteRequest as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RouteUnavailable as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


def _route_request(source, destination):
    try:
        return RouteRequest(source=source, destination=destination)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "dataset_status": DATASET_METADATA["routes"]["status"],
            "map_attribution": "© OpenStreetMap contributors",
        },
    )


@app.get("/api/stops", response_model=StopsResponse)
def available_stops() -> StopsResponse:
    stops = get_stops()
    return StopsResponse(
        stops=[BusStop.model_validate(stop) for stop in stops],
        attribution="Stop coordinates and OSM feature details © OpenStreetMap contributors, ODbL 1.0.",
    )


@app.get("/api/stops/search", response_model=StopsResponse)
def search_stops(q: str = Query(default="", max_length=80)) -> StopsResponse:
    stops = get_stops(q)
    return StopsResponse(
        stops=[BusStop.model_validate(stop) for stop in stops],
        attribution="Stop coordinates and OSM feature details © OpenStreetMap contributors, ODbL 1.0.",
    )


@app.get("/api/routes/bfs", response_model=RouteResult)
def bfs_route_get(
    source: str = Query(min_length=1),
    destination: str = Query(min_length=1),
) -> RouteResult:
    route_request = _route_request(source, destination)
    result = _run_route_service(get_bfs_route, route_request)
    return RouteResult.model_validate(result)


@app.post("/api/routes/bfs", response_model=RouteResult)
def bfs_route_post(route_request: RouteRequest) -> RouteResult:
    result = _run_route_service(get_bfs_route, route_request)
    return RouteResult.model_validate(result)


@app.get("/api/routes/dijkstra", response_model=RouteResult)
def dijkstra_route_get(
    source: str = Query(min_length=1),
    destination: str = Query(min_length=1),
) -> RouteResult:
    route_request = _route_request(source, destination)
    result = _run_route_service(get_dijkstra_route, route_request)
    return RouteResult.model_validate(result)


@app.post("/api/routes/dijkstra", response_model=RouteResult)
def dijkstra_route_post(route_request: RouteRequest) -> RouteResult:
    result = _run_route_service(get_dijkstra_route, route_request)
    return RouteResult.model_validate(result)


@app.get("/api/routes/compare", response_model=RouteComparison)
def compare_routes_get(
    source: str = Query(min_length=1),
    destination: str = Query(min_length=1),
) -> RouteComparison:
    route_request = _route_request(source, destination)
    result = _run_route_service(get_comparison, route_request)
    return RouteComparison.model_validate(result)


@app.post("/api/routes/compare", response_model=RouteComparison)
def compare_routes_post(route_request: RouteRequest) -> RouteComparison:
    result = _run_route_service(get_comparison, route_request)
    return RouteComparison.model_validate(result)


@app.post("/api/find-route", response_model=RouteComparison, include_in_schema=False)
def find_route_legacy(route_request: RouteRequest) -> RouteComparison:
    result = _run_route_service(get_comparison, route_request)
    return RouteComparison.model_validate(result)


@app.get("/api/routes/alternatives", response_model=AlternativeRoutesResponse)
def alternative_routes(
    source: str = Query(min_length=1),
    destination: str = Query(min_length=1),
    limit: int = Query(default=5, ge=1, le=10),
) -> AlternativeRoutesResponse:
    route_request = _route_request(source, destination)
    results = _run_route_service(
        lambda start, end: get_alternative_routes(start, end, limit),
        route_request,
    )
    return AlternativeRoutesResponse(
        source=source,
        destination=destination,
        routes=results,
        requested_count=limit,
    )


@app.get("/api/fares", response_model=FareResponse)
def fares(
    source: str = Query(min_length=1),
    destination: str = Query(min_length=1),
    limit: int = Query(default=5, ge=1, le=10),
) -> FareResponse:
    route_request = _route_request(source, destination)
    estimates = _run_route_service(
        lambda start, end: get_fare_estimates(start, end, limit),
        route_request,
    )
    return FareResponse(
        source=source,
        destination=destination,
        fares=estimates,
        note=(
            "Every amount is a configurable sample estimate, not an official BMTC "
            "fare. Set BUS_FARE_BASE_RUPEES and BUS_FARE_PER_KM_RUPEES to change "
            "the sample rates."
        ),
    )


@app.get("/api/graph", response_model=GraphResponse)
def graph_data() -> GraphResponse:
    return GraphResponse.model_validate(get_graph())
