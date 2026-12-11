from collections import deque
import heapq
import time

def build_graph(routes):
    graph = {}
    for a, b, km in routes:
        graph.setdefault(a, []).append((b, float(km)))
        graph.setdefault(b, []).append((a, float(km)))
    return graph

def route_distance(routes, path):
    lookup = {}
    for a, b, km in routes:
        lookup[(a, b)] = lookup[(b, a)] = float(km)
    return sum(lookup[(a, b)] for a, b in zip(path, path[1:]))

def bfs_route(routes, source, destination):
    graph = build_graph(routes)
    queue, visited = deque([(source, [source])]), {source}
    started = time.perf_counter()
    while queue:
        current, path = queue.popleft()
        if current == destination:
            elapsed = (time.perf_counter() - started) * 1000
            return {"algorithm": "BFS", "path": path, "edges": len(path)-1,
                    "distance": round(route_distance(routes, path), 2),
                    "time_ms": round(elapsed, 4)}
        for neighbour, _ in graph.get(current, []):
            if neighbour not in visited:
                visited.add(neighbour)
                queue.append((neighbour, path + [neighbour]))
    return None

def dijkstra_route(routes, source, destination):
    graph = build_graph(routes)
    started = time.perf_counter()
    heap, best = [(0.0, source, [source])], {source: 0.0}
    while heap:
        distance, current, path = heapq.heappop(heap)
        if distance > best.get(current, float("inf")):
            continue
        if current == destination:
            elapsed = (time.perf_counter() - started) * 1000
            return {"algorithm": "Dijkstra", "path": path, "edges": len(path)-1,
                    "distance": round(distance, 2), "time_ms": round(elapsed, 4)}
        for neighbour, weight in graph.get(current, []):
            candidate = distance + weight
            if candidate < best.get(neighbour, float("inf")):
                best[neighbour] = candidate
                heapq.heappush(heap, (candidate, neighbour, path + [neighbour]))
    return None


def bfs_route_trace(routes, source, destination):
    graph = build_graph(routes)
    queue, visited = deque([(source, [source])]), {source}
    traversal_order, steps = [], []
    started = time.perf_counter()

    while queue:
        current, path = queue.popleft()
        traversal_order.append(current)
        steps.append({"type": "visit", "node": current})
        if current == destination:
            steps.append({"type": "route", "path": path})
            return {
                "algorithm": "BFS",
                "path": path,
                "edges": len(path) - 1,
                "stop_count": len(path),
                "distance": round(route_distance(routes, path), 2),
                "time_ms": round((time.perf_counter() - started) * 1000, 4),
                "visited_nodes": traversal_order,
                "visited_count": len(traversal_order),
                "traversal_order": traversal_order,
                "steps": steps,
                "distance_updates": [],
            }

        for neighbour, _ in graph.get(current, []):
            steps.append({"type": "explore_edge", "from_node": current, "to_node": neighbour})
            if neighbour not in visited:
                visited.add(neighbour)
                queue.append((neighbour, path + [neighbour]))
    return None


def dijkstra_route_trace(routes, source, destination):
    graph = build_graph(routes)
    started = time.perf_counter()
    heap, best = [(0.0, source, [source])], {source: 0.0}
    traversal_order, steps, distance_updates = [], [], []

    while heap:
        distance, current, path = heapq.heappop(heap)
        if distance > best.get(current, float("inf")):
            continue
        traversal_order.append(current)
        steps.append({"type": "visit", "node": current})
        if current == destination:
            steps.append({"type": "route", "path": path})
            return {
                "algorithm": "Dijkstra",
                "path": path,
                "edges": len(path) - 1,
                "stop_count": len(path),
                "distance": round(distance, 2),
                "time_ms": round((time.perf_counter() - started) * 1000, 4),
                "visited_nodes": traversal_order,
                "visited_count": len(traversal_order),
                "traversal_order": traversal_order,
                "steps": steps,
                "distance_updates": distance_updates,
            }

        for neighbour, weight in graph.get(current, []):
            steps.append({"type": "explore_edge", "from_node": current, "to_node": neighbour})
            candidate = distance + weight
            previous = best.get(neighbour, float("inf"))
            if candidate < previous:
                best[neighbour] = candidate
                heapq.heappush(heap, (candidate, neighbour, path + [neighbour]))
                update = {
                    "from_node": current,
                    "to_node": neighbour,
                    "previous_distance": None if previous == float("inf") else round(previous, 2),
                    "updated_distance": round(candidate, 2),
                }
                distance_updates.append(update)
                steps.append({"type": "distance_update", **update})
    return None
