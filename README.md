# City Bus Route Optimiser

An interactive FastAPI dashboard for exploring routes through a small, illustrative Bengaluru bus-stop graph. The existing BFS and Dijkstra implementations are retained; the application adds loop-free alternative routes, configurable sample fare estimates, an OpenStreetMap view, and graph-search animation.

## Important data limitations

- **This is not an official BMTC route dataset and does not provide live BMTC information.** The bundled stop names and weighted connections are the original demonstration network. Connections are undirected sample links; their distances are illustrative, not verified BMTC service links, road distances, or bus alignments.
- Coordinates and OpenStreetMap feature references are recorded in `data/bus_stops.json`. Several entries point to a representative nearby stop or place anchor; they must not be interpreted as confirmation of a BMTC stop or service there.
- Map connectors are drawn as straight lines between sample nodes. They do not follow roads.
- OpenStreetMap data is available under the ODbL 1.0; see <https://www.openstreetmap.org/copyright>. The map uses OpenStreetMap tiles and requires an internet connection.
- No BMTC route numbers, schedules, ticket prices, or live vehicle tracking are claimed.

## Run on Windows PowerShell

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

The application opens at <http://127.0.0.1:8000>. Interactive API documentation is at <http://127.0.0.1:8000/docs>.

If PowerShell blocks activation, run this in the same terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

The requested direct commands also work from an environment where dependencies are installed:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Leaflet, Cytoscape.js, and Chart.js are loaded from public CDNs; an internet connection is needed for the map tiles and those visualizations. The HTML, CSS, and JavaScript frontend remains framework-free.

## Features

- Leaflet + OpenStreetMap with stop markers, click popups, connection overlays, selected-route highlighting, and automatic route bounds.
- Bus-stop partial-name search and suggestions using the backend stop-search endpoint.
- Yen's k-shortest loopless-path method for distinct alternative routes, ranked by distance and connection count.
- A fare estimator kept separate from route search. Its illustrative defaults are a ₹5 base plus ₹2.50/km; configure with `BUS_FARE_BASE_RUPEES` and `BUS_FARE_PER_KM_RUPEES`. These are sample rates, **not official BMTC fares**.
- BFS and Dijkstra comparison, with visited nodes, traversal steps, distance updates, execution time, and an interactive chart.
- Cytoscape.js network visualization populated from `GET /api/graph`, with play, pause, next-step, and reset controls.
- JSON-backed data files separate from the algorithm modules.

## API

Route endpoints use `source` and `destination` stop names as query parameters. For example:

```text
GET /api/routes/compare?source=Majestic&destination=Banashankari
```

- `GET /api/stops` - all configured stops and data attribution.
- `GET /api/stops/search?q=ban` - case-insensitive partial-name search.
- `GET /api/routes/bfs?source=...&destination=...` - minimum-edge route and trace.
- `GET /api/routes/dijkstra?source=...&destination=...` - minimum-distance route and trace.
- `GET /api/routes/alternatives?source=...&destination=...&limit=5` - distinct loop-free paths.
- `GET /api/routes/compare?source=...&destination=...` - BFS/Dijkstra comparison and traces.
- `GET /api/fares?source=...&destination=...` - configurable sample fare breakdown per alternative.
- `GET /api/graph` - nodes, coordinates, weighted edges, and dataset metadata for visualization.

The original `POST /api/routes/bfs`, `/api/routes/dijkstra`, and `/api/routes/compare` JSON interfaces remain available for compatibility. The earlier `POST /api/find-route` comparison request is also retained.

## Importing verified data

No verified official BMTC stop/route feed is bundled here. When you obtain a trusted source, prepare two JSON documents using the same structure as `data/bus_stops.json` and `data/bus_routes.json`.

Each document's `metadata` must include `source`, `source_url`, and `license`. Stop records need unique `id` and `name` values plus verified `latitude` and `longitude`. Route records need `from` and `to` stop IDs and a positive `distance_km`; route numbers are optional and should only be included when the source verifies them. Connections in this application are undirected, so only import edges when that assumption is supported by the source.

Validate without changing the bundled data:

```powershell
python import_data.py C:\path\to\verified_stops.json C:\path\to\verified_routes.json
```

Apply after reviewing the validation and source files:

```powershell
python import_data.py C:\path\to\verified_stops.json C:\path\to\verified_routes.json --apply
```

The importer checks citations, stop IDs and coordinates, edge endpoints, positive distances, and duplicate undirected connections. It cannot independently verify a publisher's claims; review source provenance and data licensing before applying.

## Tests

Run the focused Python test suite:

```powershell
python -m unittest discover -s tests -v
```

Tests cover path correctness and distinct alternatives, fare arithmetic, stop search and validation, graph metadata, data import checks, and FastAPI HTTP behavior.
