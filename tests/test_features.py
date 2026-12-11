import unittest
from pathlib import Path

import httpx

from algorithms import bfs_route, bfs_route_trace, dijkstra_route, dijkstra_route_trace
from app import app
from bus_data import BUS_ROUTES, DATA_DIR
from fare_calculator import BASE_FARE_RUPEES, PER_KM_RATE_RUPEES, estimate_fare
from import_data import validate_documents
from route_service import get_alternative_routes, get_graph, get_stops


class RouteAlgorithmTests(unittest.TestCase):
    def test_bfs_minimizes_edges_while_dijkstra_minimizes_weight(self):
        routes = [
            ("A", "B", 1),
            ("B", "D", 1),
            ("A", "C", 1),
            ("C", "D", 1),
            ("A", "D", 10),
        ]
        bfs = bfs_route(routes, "A", "D")
        dijkstra = dijkstra_route(routes, "A", "D")

        self.assertEqual(bfs["path"], ["A", "D"])
        self.assertEqual(bfs["edges"], 1)
        self.assertEqual(dijkstra["path"], ["A", "B", "D"])
        self.assertEqual(dijkstra["distance"], 2)

    def test_traces_include_traversal_and_distance_updates(self):
        routes = [("A", "B", 1), ("B", "D", 1), ("A", "D", 5)]
        bfs = bfs_route_trace(routes, "A", "D")
        dijkstra = dijkstra_route_trace(routes, "A", "D")

        self.assertEqual(bfs["visited_count"], len(bfs["visited_nodes"]))
        self.assertEqual(bfs["steps"][-1]["type"], "route")
        self.assertTrue(dijkstra["distance_updates"])
        self.assertIn("distance_update", [step["type"] for step in dijkstra["steps"]])

    def test_yen_routes_are_distinct_valid_and_ranked(self):
        alternatives = get_alternative_routes("Majestic", "Banashankari", 5)
        paths = [tuple(route["path"]) for route in alternatives]
        known_edges = {frozenset((start, end)) for start, end, _ in BUS_ROUTES}

        self.assertGreaterEqual(len(alternatives), 3)
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(
            [route["rank_by_distance"] for route in alternatives],
            list(range(1, len(alternatives) + 1)),
        )
        for path in paths:
            self.assertEqual(len(path), len(set(path)))
            self.assertTrue(
                all(frozenset(pair) in known_edges for pair in zip(path, path[1:]))
            )

    def test_sample_fare_is_configurable_and_explicitly_labelled(self):
        quote = estimate_fare(4)
        expected = round(BASE_FARE_RUPEES + 4 * PER_KM_RATE_RUPEES, 2)

        self.assertEqual(quote["estimate_rupees"], expected)
        self.assertIn("not an official", quote["label"])


class DataAndImportTests(unittest.TestCase):
    def test_partial_stop_search_and_geographic_graph_data(self):
        matches = get_stops("jaya")
        graph = get_graph()

        self.assertEqual([stop["name"] for stop in matches], ["Jayanagar"])
        self.assertEqual(len(graph["nodes"]), len(get_stops()))
        self.assertTrue(all(node["latitude"] is not None for node in graph["nodes"]))
        self.assertEqual(
            graph["metadata"]["routes"]["status"],
            "sample_not_verified_bmtc_routes",
        )

    def test_importer_requires_citations_and_valid_edges(self):
        data_dir = Path(DATA_DIR)
        stops = {
            "metadata": {
                "source": "Test source",
                "source_url": "https://example.test/stops",
                "license": "Test license",
            },
            "stops": [
                {"id": "a", "name": "A", "latitude": 12.0, "longitude": 77.0},
                {"id": "b", "name": "B", "latitude": 13.0, "longitude": 78.0},
            ],
        }
        routes = {
            "metadata": {
                "source": "Test source",
                "source_url": "https://example.test/routes",
                "license": "Test license",
                "distance_unit": "km",
            },
            "routes": [{"from": "a", "to": "b", "distance_km": 1.5}],
        }
        validate_documents(stops, routes)
        routes["routes"][0]["to"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown stop"):
            validate_documents(stops, routes)
        routes["routes"][0]["to"] = "b"
        routes["routes"][0]["distance_km"] = float("nan")
        with self.assertRaisesRegex(ValueError, "positive distance"):
            validate_documents(stops, routes)

        self.assertTrue((data_dir / "bus_stops.json").is_file())
        self.assertTrue((data_dir / "bus_routes.json").is_file())


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_homepage_and_api_docs(self):
        page = await self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn('id="routeMap"', page.text)
        self.assertIn('id="networkGraph"', page.text)
        self.assertEqual((await self.client.get("/docs")).status_code, 200)

    async def test_stops_search_and_graph_endpoints(self):
        stops = await self.client.get("/api/stops")
        search = await self.client.get("/api/stops/search", params={"q": "ban"})
        graph = await self.client.get("/api/graph")

        self.assertEqual(stops.status_code, 200)
        self.assertEqual(search.json()["stops"][0]["name"], "Banashankari")
        self.assertGreaterEqual(len(graph.json()["edges"]), 10)

    async def test_route_comparison_alternatives_and_fares(self):
        params = {"source": "Majestic", "destination": "Banashankari"}
        comparison = await self.client.get("/api/routes/compare", params=params)
        alternatives = await self.client.get("/api/routes/alternatives", params=params)
        fares = await self.client.get("/api/fares", params=params)

        self.assertEqual(comparison.status_code, 200)
        self.assertEqual(comparison.json()["bfs"]["algorithm"], "BFS")
        self.assertTrue(comparison.json()["dijkstra"]["distance_updates"])
        self.assertGreaterEqual(len(alternatives.json()["routes"]), 3)
        self.assertEqual(
            len({tuple(route["path"]) for route in alternatives.json()["routes"]}),
            len(alternatives.json()["routes"]),
        )
        self.assertIn("not an official", fares.json()["note"])
        self.assertTrue(fares.json()["fares"][0]["fare"]["formula"])

    async def test_individual_algorithms_and_post_compatibility(self):
        params = {"source": "Majestic", "destination": "Banashankari"}
        bfs = await self.client.get("/api/routes/bfs", params=params)
        dijkstra = await self.client.get("/api/routes/dijkstra", params=params)
        legacy = await self.client.post("/api/routes/compare", json=params)
        previous_api = await self.client.post("/api/find-route", json=params)

        self.assertEqual(bfs.status_code, 200)
        self.assertEqual(dijkstra.status_code, 200)
        self.assertEqual(bfs.json()["stop_count"], bfs.json()["edges"] + 1)
        self.assertEqual(dijkstra.json()["algorithm"], "Dijkstra")
        self.assertEqual(legacy.status_code, 200)
        self.assertEqual(previous_api.status_code, 200)

    async def test_invalid_and_same_stop_requests_are_rejected(self):
        invalid = await self.client.get(
            "/api/routes/bfs",
            params={"source": "Unknown", "destination": "Banashankari"},
        )
        same = await self.client.get(
            "/api/routes/compare",
            params={"source": "Majestic", "destination": "Majestic"},
        )

        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(same.status_code, 400)


if __name__ == "__main__":
    unittest.main()
