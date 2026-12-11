import heapq
from collections import defaultdict


def _shortest_path(routes, source, destination, blocked_nodes, blocked_edges):
    graph = defaultdict(list)
    for start, end, distance in routes:
        if frozenset((start, end)) in blocked_edges:
            continue
        if start not in blocked_nodes and end not in blocked_nodes:
            graph[start].append((end, float(distance)))
            graph[end].append((start, float(distance)))

    heap = [(0.0, (source,))]
    best = {source: 0.0}
    while heap:
        distance, path = heapq.heappop(heap)
        current = path[-1]
        if distance > best.get(current, float("inf")):
            continue
        if current == destination:
            return list(path), distance
        for neighbour, weight in sorted(graph.get(current, [])):
            if neighbour in path:
                continue
            candidate = distance + weight
            if candidate < best.get(neighbour, float("inf")):
                best[neighbour] = candidate
                heapq.heappush(heap, (candidate, path + (neighbour,)))
    return None


def k_shortest_loopless_paths(routes, source, destination, limit=5):
    """Return unique loopless paths in increasing distance using Yen's algorithm."""
    first = _shortest_path(routes, source, destination, set(), set())
    if first is None:
        return []

    accepted = [first]
    candidates = []
    candidate_paths = set()

    for _ in range(1, limit):
        previous_path = accepted[-1][0]
        for spur_index in range(len(previous_path) - 1):
            root = previous_path[: spur_index + 1]
            blocked_edges = set()
            for path, _ in accepted:
                if len(path) > spur_index + 1 and path[: spur_index + 1] == root:
                    blocked_edges.add(frozenset((path[spur_index], path[spur_index + 1])))

            spur = _shortest_path(
                routes,
                root[-1],
                destination,
                set(root[:-1]),
                blocked_edges,
            )
            if spur is None:
                continue

            candidate_path = root[:-1] + spur[0]
            candidate_key = tuple(candidate_path)
            if candidate_key in candidate_paths or any(
                candidate_path == path for path, _ in accepted
            ):
                continue
            root_distance = sum(
                next(
                    float(weight)
                    for start, end, weight in routes
                    if {start, end} == {left, right}
                )
                for left, right in zip(root, root[1:])
            )
            candidate_distance = root_distance + spur[1]
            heapq.heappush(
                candidates,
                (candidate_distance, candidate_key),
            )
            candidate_paths.add(candidate_key)

        if not candidates:
            break
        distance, path = heapq.heappop(candidates)
        candidate_paths.remove(path)
        accepted.append((list(path), distance))

    return accepted
