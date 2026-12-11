# City Bus Route Optimiser

## Project Overview

City Bus Route Optimiser is a web-based application developed to find and compare bus routes between two selected bus stops. It uses graph algorithms to identify suitable routes based on the number of stops and travel distance.

The application provides route suggestions, alternative paths, fare estimation, bus stop search, and visual representation of the bus network through an interactive map.

The main objective of this project is to demonstrate how graph algorithms can be applied to real-world public transportation problems.

## Objectives

- Find suitable bus routes between source and destination stops.
- Identify routes with fewer stops.
- Calculate routes based on minimum distance.
- Provide alternative route suggestions.
- Estimate travel fares.
- Visualize connections between bus stops.
- Understand and compare different graph algorithms.

## Features

### 1. Route Planning

Select a starting bus stop and destination to find a suitable route between them.

### 2. Breadth-First Search (BFS)

BFS is used to find a route with the minimum number of edges (bus-stop connections) in an unweighted graph.

### 3. Dijkstra's Algorithm

Dijkstra's algorithm finds the shortest-distance route by considering the weights assigned to connections between bus stops.

### 4. Alternative Routes

The application uses Yen's K-Shortest Paths algorithm to identify multiple alternative routes between two locations.

### 5. Fare Calculator

Provides an estimated fare based on the route information available in the application.

### 6. BFS vs Dijkstra Comparison

Allows users to understand the difference between BFS and Dijkstra's algorithm based on their route-finding approaches.

### 7. Bus Stop Search

Allows users to search for bus stops and select locations for route planning.

### 8. Interactive Map

Displays the bus network and route information using Leaflet and OpenStreetMap.

### 9. Graph Visualization

Provides a visual representation of the bus network and helps understand how bus stops are connected.

## Algorithms Used

| Algorithm                  | Purpose                                                                              |
| -------------------------- | ------------------------------------------------------------------------------------ |
| Breadth-First Search (BFS) | Finds a route with the minimum number of edges in an unweighted graph.               |
| Dijkstra's Algorithm       | Finds the minimum-distance route in a weighted graph with non-negative edge weights. |
| Yen's K-Shortest Paths     | Finds multiple shortest simple paths between two nodes.                              |

## How the Application Works

1. The user opens the application in a web browser.
2. The user selects the source and destination bus stops.
3. The application processes the bus network as a graph.
4. The selected graph algorithm calculates the route.
5. The application displays the route details.
6. Users can explore alternative routes and fare estimates.
7. The interactive map helps users understand the route visually.

## Technologies Used

### Backend

- Python
- FastAPI

### Frontend

- HTML
- CSS
- JavaScript

### Mapping

- Leaflet
- OpenStreetMap

### Algorithms

- Breadth-First Search
- Dijkstra's Algorithm
- Yen's K-Shortest Paths

### Data Storage

- JSON files for bus stop and route data

## Project Structure

```text
City_Bus_Route_Optimiser/
│
├── app.py
├── algorithms.py
├── alternative_routes.py
├── bus_data.py
├── fare_calculator.py
├── import_data.py
├── models.py
├── route_service.py
│
├── data/
│   ├── bus_routes.json
│   └── bus_stops.json
│
├── static/
│   ├── script.js
│   └── style.css
│
├── templates/
│   └── index.html
│
├── tests/
│   └── test_features.py
│
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Git
- A web browser

### Step 1: Clone the Repository

```bash
git clone https://github.com/k-vinod-kumar-reddy18/city-bus-route-optimiser.git
```

### Step 2: Navigate to the Project Directory

```bash
cd city-bus-route-optimiser
```

### Step 3: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
python -m uvicorn app:app --reload
```

### Step 5: Open the Application

Open the following URL in your browser:

```text
http://127.0.0.1:8000
```

## API Documentation

The project uses FastAPI to provide backend functionality.

Once the application is running, access the interactive API documentation at:

```text
http://127.0.0.1:8000/docs
```

## Testing

Run the available unit tests using:

```bash
python -m unittest discover -s tests -v
```

## Advantages

- Helps users explore different route options.
- Demonstrates practical applications of graph algorithms.
- Provides multiple route-finding approaches.
- Makes route comparison easier.
- Combines backend development with interactive map visualization.
- Provides a simple and user-friendly interface.

## Future Enhancements

- Integration with verified real-time BMTC bus information.
- Live bus tracking.
- Real-time traffic-based route optimization.
- Estimated journey time calculation.
- Mobile-friendly application.
- Integration with live public transportation APIs.

##







