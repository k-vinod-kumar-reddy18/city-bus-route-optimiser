const state = {
  stops: [],
  graph: null,
  routes: [],
  selectedRoute: null,
  comparison: null,
  maps: {},
  routeLayer: null,
  markers: new Map(),
  cy: null,
  charts: {},
  animationSteps: [],
  animationIndex: 0,
  animationTimer: null,
  visited: [],
};

const byId = (id) => document.getElementById(id);

async function api(url) {
  const response = await fetch(url);
  let data;
  try { data = await response.json(); } catch (_) { data = {}; }
  if (!response.ok) {
    throw new Error(Array.isArray(data.detail) ? data.detail.map((item) => item.msg).join(", ") : data.detail || "The request could not be completed.");
  }
  return data;
}

function formatDistance(value) {
  return `${Number(value).toFixed(2)} km`;
}

function formatFare(value) {
  return `₹${Number(value).toFixed(2)}`;
}

function showMessage(id, text, success = false) {
  const element = byId(id);
  if (!element) return;
  element.textContent = text;
  element.classList.toggle("success", success);
}

function navigate(page) {
  document.querySelectorAll(".page").forEach((section) => section.classList.toggle("active", section.id === `${page}Page`));
  document.querySelectorAll(".nav-item").forEach((item) => item.classList.toggle("active", item.dataset.page === page));
  const titles = {
    dashboard: "Dashboard", planner: "Route Planner", alternatives: "Alternative Routes",
    fare: "Fare Calculator", compare: "BFS vs Dijkstra", graph: "Graph Visualization", search: "Bus Stop Search",
  };
  byId("pageTitle").textContent = titles[page];
  window.scrollTo({ top: 0, behavior: "smooth" });
  if (page === "planner" && state.maps.planner) state.maps.planner.invalidateSize();
  if (page === "dashboard" && state.maps.dashboard) state.maps.dashboard.invalidateSize();
  if (page === "graph" && state.cy) state.cy.resize();
}

document.querySelectorAll(".nav-item").forEach((item) => item.addEventListener("click", () => navigate(item.dataset.page)));
document.querySelectorAll("[data-goto]").forEach((button) => button.addEventListener("click", () => navigate(button.dataset.goto)));

function closeSuggestions(element) {
  element.replaceChildren();
  element.classList.remove("open");
}

function bindStopSearch(input, list, onSelect) {
  let requestNumber = 0;
  const search = async () => {
    const current = ++requestNumber;
    try {
      const data = await api(`/api/stops/search?q=${encodeURIComponent(input.value.trim())}`);
      if (current !== requestNumber) return;
      list.replaceChildren();
      if (!data.stops.length) {
        const empty = document.createElement("div");
        empty.className = "suggestion-empty";
        empty.textContent = "No matching bus stops.";
        list.appendChild(empty);
      } else {
        data.stops.slice(0, 8).forEach((stop) => {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "suggestion-option";
          button.textContent = stop.name;
          button.addEventListener("click", () => {
            input.value = stop.name;
            closeSuggestions(list);
            if (onSelect) onSelect(stop);
          });
          list.appendChild(button);
        });
      }
      list.classList.add("open");
    } catch (error) {
      showMessage("message", error.message);
    }
  };
  input.addEventListener("input", search);
  input.addEventListener("focus", search);
  input.addEventListener("keydown", (event) => { if (event.key === "Escape") closeSuggestions(list); });
  document.addEventListener("click", (event) => {
    if (!input.contains(event.target) && !list.contains(event.target)) closeSuggestions(list);
  });
}

function stopCoordinates(stop) {
  if (stop.latitude == null || stop.longitude == null) return null;
  return [stop.latitude, stop.longitude];
}

function markerPopup(stop) {
  const container = document.createElement("div");
  const name = document.createElement("strong");
  name.textContent = stop.name;
  container.appendChild(name);
  if (stop.osm) {
    const feature = document.createElement("div");
    feature.textContent = stop.osm.feature_name || stop.osm.feature_type || "OpenStreetMap feature";
    container.appendChild(feature);
    const note = document.createElement("small");
    note.textContent = stop.osm.location_note || "Location reference";
    container.appendChild(note);
  }
  return container;
}

function initialiseMaps() {
  if (!window.L) {
    byId("mapMessage").textContent = "Leaflet could not load. Check your internet connection.";
    byId("mapMessage").classList.remove("hidden");
    return;
  }
  ["dashboard", "planner"].forEach((key) => {
    const elementId = key === "dashboard" ? "routeMap" : "plannerMap";
    const map = L.map(elementId, { attributionControl: false }).setView([12.9716, 77.5946], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19 }).addTo(map);
    state.maps[key] = map;
  });
  const bounds = [];
  state.graph.nodes.forEach((node) => {
    const stop = state.stops.find((item) => item.id === node.id);
    if (!stop) return;
    const position = stopCoordinates(stop);
    if (!position) return;
    bounds.push(position);
  });
  Object.values(state.maps).forEach((map) => {
    state.graph.nodes.forEach((node) => {
      const stop = state.stops.find((item) => item.id === node.id);
      if (!stop) return;
      const position = stopCoordinates(stop);
      if (!position) return;
      const marker = L.circleMarker(position, {
        radius: 6, color: "#fff", weight: 2, fillColor: "#6684ad", fillOpacity: 1,
      }).bindPopup(markerPopup(stop)).addTo(map);
      const existing = state.markers.get(stop.name) || [];
      existing.push(marker);
      state.markers.set(stop.name, existing);
    });
  });
  if (bounds.length) {
    const fit = L.latLngBounds(bounds).pad(.14);
    Object.values(state.maps).forEach((map) => map.fitBounds(fit));
  }
  if (state.graph.edges.length) {
    Object.values(state.maps).forEach((map) => {
      state.graph.edges.forEach((edge) => {
        const source = state.graph.nodes.find((node) => node.id === edge.source);
        const target = state.graph.nodes.find((node) => node.id === edge.target);
        if (!source || !target) return;
        L.polyline([[source.latitude, source.longitude], [target.latitude, target.longitude]], {
          color: "#acb7c6", weight: 2, opacity: .58, dashArray: "5 6",
        }).bindTooltip(`${edge.distance_km} km · sample connection`).addTo(map);
      });
    });
  }
  byId("mapMessage").textContent = "Straight-line sample connections are not road alignments.";
  byId("mapMessage").classList.remove("hidden");
}

function highlightRoute(path) {
  if (!state.maps.dashboard || !state.maps.planner) return;
  [state.maps.dashboard, state.maps.planner].forEach((map) => {
    if (map._routeLayer) map.removeLayer(map._routeLayer);
    const layer = L.layerGroup();
    const latlngs = [];
    path.forEach((name) => {
      const stop = state.stops.find((item) => item.name === name);
      const position = stop ? stopCoordinates(stop) : null;
      if (position) latlngs.push(position);
    });
    if (latlngs.length > 1) L.polyline(latlngs, { color: "#4d73d8", weight: 7, opacity: .95 }).addTo(layer);
    layer.addTo(map);
    map._routeLayer = layer;
    if (latlngs.length > 1) map.fitBounds(L.latLngBounds(latlngs).pad(.22), { maxZoom: 14 });
  });
  state.markers.forEach((markers, name) => {
    const origin = name === path[0];
    const destination = name === path[path.length - 1];
    const onRoute = path.includes(name);
    markers.forEach((marker) => {
      marker.setStyle({
        radius: origin || destination ? 9 : onRoute ? 7 : 6,
        fillColor: origin ? "#2a9a78" : destination ? "#d86161" : "#6684ad",
      });
    });
  });
}

function renderSelectedRoute(route) {
  state.selectedRoute = route;
  byId("selectedRouteTitle").textContent = `Route ${route.rank_by_distance || 1}`;
  byId("selectedRoutePath").textContent = route.path.join(" → ");
  byId("selectedDistance").textContent = formatDistance(route.distance);
  byId("selectedStopCount").textContent = route.stop_count;
  byId("selectedFare").textContent = formatFare(route.fare.estimate_rupees);
  highlightRoute(route.path);
  document.querySelectorAll(".dashboard-route").forEach((card) => card.classList.toggle("selected", card.dataset.routeId === route.route_id));
  document.querySelectorAll(".route-card").forEach((card) => card.classList.toggle("selected", card.dataset.routeId === route.route_id));
}

function makeBadge(text, good) {
  const badge = document.createElement("span");
  badge.className = `route-badge${good ? " good" : ""}`;
  badge.textContent = text;
  return badge;
}

function renderRouteCards(routes) {
  state.routes = routes;
  const container = byId("routeCards");
  container.replaceChildren();
  if (!routes.length) {
    container.innerHTML = '<div class="empty-state">No alternative route was found for this journey.</div>';
    return;
  }
  routes.forEach((route) => {
    const card = document.createElement("article");
    card.className = "route-card";
    card.dataset.routeId = route.route_id;
    const top = document.createElement("div");
    top.className = "route-card-top";
    top.innerHTML = `<h3>Route ${route.rank_by_distance}</h3><span class="route-rank">Rank #${route.rank_by_distance}</span>`;
    const badges = document.createElement("div");
    badges.className = "route-badges";
    if (route.is_shortest_distance) badges.append(makeBadge("Shortest distance", true));
    if (route.is_minimum_stops) badges.append(makeBadge("Fewest stops", true));
    const path = document.createElement("p");
    path.className = "route-path";
    path.textContent = route.path.join(" → ");
    const stats = document.createElement("div");
    stats.className = "route-card-stats";
    [["Distance", formatDistance(route.distance)], ["Stops", route.stop_count], ["Connections", route.edges], ["Fare", formatFare(route.fare.estimate_rupees)]].forEach(([label, value]) => {
      const item = document.createElement("div");
      item.innerHTML = `<span>${label}</span><strong>${value}</strong>`;
      stats.appendChild(item);
    });
    const breakdown = document.createElement("p");
    breakdown.className = "fare-breakdown";
    breakdown.textContent = `Base ₹${route.fare.base_fare_rupees.toFixed(2)} + distance ₹${route.fare.distance_charge_rupees.toFixed(2)} (sample)`;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary-button";
    button.textContent = "Show on map";
    button.addEventListener("click", () => {
      renderSelectedRoute(route);
      navigate("planner");
    });
    card.append(top, badges, path, stats, breakdown, button);
    container.appendChild(card);
  });
  const dashboard = byId("dashboardRoutes");
  dashboard.replaceChildren();
  routes.slice(0, 4).forEach((route) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "dashboard-route";
    button.dataset.routeId = route.route_id;
    button.innerHTML = `<span class="route-number">${route.rank_by_distance}</span><span><strong>${route.path[0]} → ${route.path.at(-1)}</strong><small>${route.stop_count} stops · ${formatDistance(route.distance)}</small></span><b>${formatFare(route.fare.estimate_rupees)}</b>`;
    button.addEventListener("click", () => renderSelectedRoute(route));
    dashboard.appendChild(button);
  });
  renderSelectedRoute(routes.find((route) => route.is_shortest_distance) || routes[0]);
}

function renderFareBreakdown(elementId, fare) {
  const element = byId(elementId);
  if (!element) return;
  element.innerHTML = "";
  [
    ["Base fare", fare.base_fare_rupees],
    ["Distance charge", fare.distance_charge_rupees],
    ["Distance", fare.distance_km],
  ].forEach(([label, value]) => {
    const row = document.createElement("div");
    row.innerHTML = `<span>${label}</span><b>${label === "Distance" ? formatDistance(value) : formatFare(value)}</b>`;
    element.appendChild(row);
  });
}

function renderComparison(comparison) {
  state.comparison = comparison;
  const bfs = comparison.bfs, dijkstra = comparison.dijkstra;
  byId("bfsStops").textContent = `${bfs.stop_count} stops · ${bfs.edges} connections`;
  byId("dijkstraStops").textContent = `${dijkstra.stop_count} stops · ${dijkstra.edges} connections`;
  byId("bfsDistance").textContent = formatDistance(bfs.distance);
  byId("dijkstraDistance").textContent = formatDistance(dijkstra.distance);
  byId("bfsTime").textContent = `${bfs.time_ms} ms`;
  byId("dijkstraTime").textContent = `${dijkstra.time_ms} ms`;
  byId("bfsVisited").textContent = bfs.visited_count;
  byId("dijkstraVisited").textContent = dijkstra.visited_count;
  byId("comparisonExplanation").textContent = comparison.explanation;
  byId("dashBfsDistance").textContent = formatDistance(bfs.distance);
  byId("dashDijkstraDistance").textContent = formatDistance(dijkstra.distance);
  byId("dashBfsStops").textContent = `${bfs.edges} connections`;
  byId("dashDijkstraStops").textContent = `${dijkstra.edges} connections`;
  renderCharts(bfs, dijkstra);
  prepareAnimation();
}

function chartData(bfs, dijkstra) {
  return {
    labels: ["BFS", "Dijkstra"],
    datasets: [
      { label: "Distance (km)", data: [bfs.distance, dijkstra.distance], backgroundColor: "#5a7ed1", borderRadius: 5, yAxisID: "distance" },
      { label: "Connections", data: [bfs.edges, dijkstra.edges], backgroundColor: "#54af9a", borderRadius: 5, yAxisID: "connections" },
    ],
  };
}

function renderCharts(bfs, dijkstra) {
  if (!window.Chart) return;
  const options = {
    responsive: true,
    plugins: { legend: { position: "bottom", labels: { boxWidth: 8, font: { size: 8 } } } },
    scales: {
      distance: { beginAtZero: true, position: "left", ticks: { font: { size: 8 } }, grid: { color: "#edf0f5" } },
      connections: { beginAtZero: true, position: "right", ticks: { precision: 0, font: { size: 8 } }, grid: { drawOnChartArea: false } },
    },
  };
  ["comparisonChart", "dashboardChart"].forEach((id) => {
    if (state.charts[id]) state.charts[id].destroy();
    state.charts[id] = new Chart(byId(id), { type: "bar", data: chartData(bfs, dijkstra), options: id === "dashboardChart" ? { ...options, maintainAspectRatio: false } : options });
  });
}

function initialiseGraph() {
  if (!window.cytoscape) {
    byId("traceStatus").textContent = "Cytoscape could not load.";
    return;
  }
  const elements = [
    ...state.graph.nodes.map((node) => ({ data: { id: node.id, label: node.label } })),
    ...state.graph.edges.map((edge) => ({ data: { id: edge.id, source: edge.source, target: edge.target, label: `${edge.distance_km} km` } })),
  ];
  state.cy = cytoscape({
    container: byId("networkGraph"),
    elements,
    layout: { name: "circle", fit: true, padding: 35 },
    style: [
      { selector: "node", style: { label: "data(label)", "font-size": 9, "text-wrap": "wrap", "text-max-width": 70, "text-valign": "bottom", "text-margin-y": 6, "background-color": "#9aa9bd", width: 24, height: 24, "border-width": 2, "border-color": "#fff", color: "#405069" } },
      { selector: "edge", style: { label: "data(label)", "font-size": 8, "text-background-color": "#fff", "text-background-opacity": .9, "line-color": "#c5ceda", width: 2, "curve-style": "bezier", color: "#7c8899" } },
      { selector: "node.visited", style: { "background-color": "#efb44e" } },
      { selector: "edge.explored", style: { "line-color": "#e9ae42", width: 3 } },
      { selector: "node.finalPath", style: { "background-color": "#4d73d8", width: 30, height: 30 } },
      { selector: "edge.finalPath", style: { "line-color": "#4d73d8", width: 5 } },
    ],
  });
}

function stopAnimation() {
  if (state.animationTimer) clearInterval(state.animationTimer);
  state.animationTimer = null;
  byId("pauseAnimation").disabled = true;
}

function resetAnimation() {
  stopAnimation();
  state.animationIndex = 0;
  state.visited = [];
  if (state.cy) state.cy.elements().removeClass("visited explored finalPath");
  byId("stepCount").textContent = `0 / ${state.animationSteps.length}`;
  byId("visitedNodes").textContent = "—";
  byId("distanceUpdates").textContent = "—";
  byId("traceStatus").textContent = state.animationSteps.length ? "Ready. Play or advance one step at a time." : "Find a route to load traversal animation.";
  byId("nextStep").disabled = !state.animationSteps.length;
  byId("playAnimation").disabled = !state.animationSteps.length;
}

function prepareAnimation() {
  stopAnimation();
  if (!state.comparison) return;
  const route = byId("algorithmSelect").value === "bfs" ? state.comparison.bfs : state.comparison.dijkstra;
  state.animationSteps = route.steps || [];
  resetAnimation();
}

function graphEdgeId(sourceName, targetName) {
  const source = state.stops.find((stop) => stop.name === sourceName);
  const target = state.stops.find((stop) => stop.name === targetName);
  return source && target ? [source.id, target.id].sort().join("--") : null;
}

function applyAnimationStep() {
  if (state.animationIndex >= state.animationSteps.length) { stopAnimation(); return; }
  const step = state.animationSteps[state.animationIndex++];
  byId("stepCount").textContent = `${state.animationIndex} / ${state.animationSteps.length}`;
  if (step.type === "visit") {
    const stop = state.stops.find((item) => item.name === step.node);
    if (stop && state.cy) state.cy.getElementById(stop.id).addClass("visited");
    if (!state.visited.includes(step.node)) state.visited.push(step.node);
    byId("visitedNodes").textContent = state.visited.join(" · ");
    byId("traceStatus").textContent = `Visited ${step.node}.`;
  } else if (step.type === "explore_edge") {
    const id = graphEdgeId(step.from_node, step.to_node);
    if (id && state.cy) state.cy.getElementById(id).addClass("explored");
    byId("traceStatus").textContent = `Exploring ${step.from_node} → ${step.to_node}.`;
  } else if (step.type === "distance_update") {
    const updates = byId("distanceUpdates");
    if (updates.textContent === "—") updates.textContent = "";
    const line = document.createElement("div");
    line.textContent = `${step.to_node}: ${step.updated_distance.toFixed(2)} km`;
    updates.prepend(line);
    byId("traceStatus").textContent = `Updated distance to ${step.to_node}.`;
  } else if (step.type === "route") {
    step.path.forEach((name) => {
      const stop = state.stops.find((item) => item.name === name);
      if (stop && state.cy) state.cy.getElementById(stop.id).addClass("finalPath");
    });
    step.path.slice(1).forEach((name, index) => {
      const id = graphEdgeId(step.path[index], name);
      if (id && state.cy) state.cy.getElementById(id).addClass("finalPath");
    });
    highlightRoute(step.path);
    byId("traceStatus").textContent = `Final route: ${step.path.join(" → ")}.`;
  }
  if (state.animationIndex >= state.animationSteps.length) {
    stopAnimation();
    byId("nextStep").disabled = true;
    byId("playAnimation").disabled = true;
  }
}

function canonicalStop(value, label) {
  const stop = state.stops.find((item) => item.name.toLocaleLowerCase() === value.trim().toLocaleLowerCase());
  if (!stop) throw new Error(`${label} is unavailable. Select a stop from the suggestions.`);
  return stop.name;
}

async function findRoutes() {
  const button = byId("findRoutes");
  button.disabled = true;
  showMessage("message", "");
  try {
    const source = canonicalStop(byId("source").value, "Starting stop");
    const destination = canonicalStop(byId("destination").value, "Destination stop");
    if (source === destination) throw new Error("Choose two different bus stops.");
    byId("source").value = source;
    byId("destination").value = destination;
    const query = `source=${encodeURIComponent(source)}&destination=${encodeURIComponent(destination)}`;
    const [alternatives, comparison, fares] = await Promise.all([
      api(`/api/routes/alternatives?${query}&limit=5`),
      api(`/api/routes/compare?${query}`),
      api(`/api/fares?${query}&limit=5`),
    ]);
    const fareMap = new Map(fares.fares.map((route) => [route.route_id, route]));
    alternatives.routes.forEach((route) => { route.fare = fareMap.get(route.route_id)?.fare || route.fare; });
    renderRouteCards(alternatives.routes);
    renderComparison(comparison);
    const recommended = alternatives.routes.find((route) => route.is_shortest_distance) || alternatives.routes[0];
    if (recommended) {
      byId("dashFare").textContent = formatFare(recommended.fare.estimate_rupees);
      renderFareBreakdown("dashFareBreakdown", recommended.fare);
    }
    showMessage("message", `Found ${alternatives.routes.length} route(s).`, true);
  } catch (error) {
    showMessage("message", error.message);
  } finally {
    button.disabled = false;
  }
}

async function calculateFare() {
  showMessage("fareMessage", "Calculating…");
  try {
    const source = canonicalStop(byId("fareSource").value, "Starting stop");
    const destination = canonicalStop(byId("fareDestination").value, "Destination stop");
    const data = await api(`/api/fares?source=${encodeURIComponent(source)}&destination=${encodeURIComponent(destination)}&limit=5`);
    if (!data.fares.length) {
      byId("fareOptions").innerHTML = '<div class="empty-state">No fare estimates available.</div>';
      return;
    }
    const first = data.fares[0];
    byId("fareTotal").textContent = formatFare(first.fare.estimate_rupees);
    renderFareBreakdown("fareBreakdown", first.fare);
    const options = byId("fareOptions");
    options.replaceChildren();
    data.fares.forEach((route) => {
      const card = document.createElement("article");
      card.className = "fare-option";
      card.innerHTML = `<span>Route ${route.rank_by_distance}</span><strong>${formatFare(route.fare.estimate_rupees)}</strong><span>${formatDistance(route.distance)} · ${route.stop_count} stops</span>`;
      options.appendChild(card);
    });
    showMessage("fareMessage", data.note, true);
  } catch (error) {
    showMessage("fareMessage", error.message);
  }
}

function renderStopResults(matches) {
  const container = byId("stopResults");
  container.replaceChildren();
  if (!matches.length) {
    container.innerHTML = '<div class="empty-state">No bus stops match this search.</div>';
    return;
  }
  matches.forEach((stop) => {
    const card = document.createElement("article");
    card.className = "stop-result";
    card.innerHTML = `<strong>${stop.name}</strong><span>${stop.osm?.feature_name || "OpenStreetMap location reference"}</span>`;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Use in route planner";
    button.addEventListener("click", () => {
      byId("source").value = stop.name;
      navigate("planner");
    });
    card.appendChild(button);
    container.appendChild(card);
  });
}

async function searchStops() {
  const query = byId("stopSearch").value.trim();
  try {
    const data = await api(`/api/stops/search?q=${encodeURIComponent(query)}`);
    renderStopResults(data.stops);
    showMessage("searchStatus", `${data.stops.length} stop(s) found.`, true);
  } catch (error) {
    showMessage("searchStatus", error.message);
  }
}

async function loadApplication() {
  try {
    const [stopsResponse, graph] = await Promise.all([api("/api/stops"), api("/api/graph")]);
    state.stops = stopsResponse.stops;
    state.graph = graph;
    byId("stopCount").textContent = state.stops.length;
    byId("routeCount").textContent = graph.edges.length;
    const routeStatus = graph.metadata?.routes?.status || "sample";
    const isVerified = routeStatus.includes("verified");
    byId("datasetStatus").textContent = isVerified ? "Verified" : "Sample";
    byId("datasetSource").textContent = isVerified ? "Verified route data" : "Not official BMTC data";
    byId("dataBadge").textContent = isVerified ? "Verified BMTC data" : "Sample data";
    byId("dataBadge").classList.toggle("verified", isVerified);
    byId("systemStatus").textContent = "Backend operational";
    initialiseMaps();
    initialiseGraph();
    bindStopSearch(byId("source"), byId("sourceSuggestions"));
    bindStopSearch(byId("destination"), byId("destinationSuggestions"));
    bindStopSearch(byId("fareSource"), byId("fareSourceSuggestions"));
    bindStopSearch(byId("fareDestination"), byId("fareDestinationSuggestions"));
    renderStopResults(state.stops);
    await findRoutes();
  } catch (error) {
    byId("systemStatus").textContent = "Backend unavailable";
    byId("routeCards").innerHTML = `<div class="error-state">${error.message}</div>`;
    byId("dashboardRoutes").innerHTML = `<div class="error-state">${error.message}</div>`;
    showMessage("message", `Could not load backend data: ${error.message}`);
  }
}

byId("findRoutes").addEventListener("click", findRoutes);
byId("swapStops").addEventListener("click", () => {
  const source = byId("source").value;
  byId("source").value = byId("destination").value;
  byId("destination").value = source;
});
byId("calculateFare").addEventListener("click", calculateFare);
byId("stopSearch").addEventListener("input", searchStops);
byId("algorithmSelect").addEventListener("change", prepareAnimation);
byId("nextStep").addEventListener("click", applyAnimationStep);
byId("resetAnimation").addEventListener("click", resetAnimation);
byId("playAnimation").addEventListener("click", () => {
  if (!state.animationSteps.length || state.animationTimer) return;
  byId("pauseAnimation").disabled = false;
  state.animationTimer = setInterval(applyAnimationStep, 550);
});
byId("pauseAnimation").addEventListener("click", stopAnimation);

loadApplication();
