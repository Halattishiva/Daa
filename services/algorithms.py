"""
DAA Algorithms — Emergency Healthcare Optimization
====================================================
1. Dijkstra  → Shortest ambulance route via OSRM (real roads)
2. Greedy    → Best hospital: distance + bed availability + severity
3. Heap/PQ   → Priority queue: CRITICAL patients served first
"""

import heapq
import httpx
from math import radians, sin, cos, sqrt, atan2
from typing import Optional
from models.database import SeverityLevel

# ── 1. DIJKSTRA via OSRM ──────────────────────────────
async def get_shortest_route(origin_lat, origin_lng, dest_lat, dest_lng) -> dict:
    """
    Calls OSRM which runs Dijkstra on real OpenStreetMap road graph.
    Returns distance (km), duration (seconds), and route polyline.
    """
    url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{origin_lng},{origin_lat};{dest_lng},{dest_lat}"
        f"?overview=full&geometries=geojson"
    )
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.get(url)
            data = res.json()
        if data.get("code") == "Ok":
            route = data["routes"][0]
            return {
                "distance_km": round(route["distance"] / 1000, 2),
                "duration_seconds": int(route["duration"]),
                "polyline": route["geometry"]["coordinates"],
                "source": "osrm_dijkstra"
            }
    except Exception as e:
        print(f"[OSRM] Failed: {e} — using haversine fallback")

    dist = haversine_distance(origin_lat, origin_lng, dest_lat, dest_lng)
    return {
        "distance_km": round(dist, 2),
        "duration_seconds": int((dist / 30) * 3600),
        "polyline": [],
        "source": "haversine_fallback"
    }


def dijkstra_manual(graph: dict, start: str, end: str):
    """Pure Dijkstra for custom graph. graph = {'A': {'B': 5}, ...}"""
    dist = {n: float('inf') for n in graph}
    dist[start] = 0
    prev = {n: None for n in graph}
    pq = [(0, start)]

    while pq:
        cost, node = heapq.heappop(pq)
        if cost > dist[node]:
            continue
        for neighbor, weight in graph[node].items():
            d = cost + weight
            if d < dist[neighbor]:
                dist[neighbor] = d
                prev[neighbor] = node
                heapq.heappush(pq, (d, neighbor))

    path, node = [], end
    while node:
        path.append(node)
        node = prev[node]
    return dist[end], list(reversed(path))


# ── 2. GREEDY HOSPITAL SELECTION ─────────────────────
def select_best_hospital(lat: float, lng: float, severity: SeverityLevel, hospitals: list):
    """Greedy: filter eligible hospitals, then pick nearest one."""
    eligible = []
    for h in hospitals:
        if not h.is_active:
            continue
        if severity == SeverityLevel.CRITICAL and h.icu_available > 0:
            eligible.append(h)
        elif severity == SeverityLevel.SERIOUS and (h.icu_available > 0 or h.general_available > 0):
            eligible.append(h)
        elif severity in [SeverityLevel.MODERATE, SeverityLevel.NORMAL] and h.general_available > 0:
            eligible.append(h)

    if not eligible:
        eligible = [h for h in hospitals if h.is_active and (h.icu_available + h.general_available) > 0]

    if not eligible:
        return None

    return min(eligible, key=lambda h: haversine_distance(lat, lng, h.lat, h.lng))


def score_hospitals(lat: float, lng: float, severity: SeverityLevel, hospitals: list) -> list:
    """Returns all hospitals with composite greedy score for admin view."""
    scored = []
    for h in hospitals:
        dist = haversine_distance(lat, lng, h.lat, h.lng)
        bed_score = (h.icu_available + h.general_available) / max(h.icu_beds + h.general_beds, 1)
        severity_ok = (severity == SeverityLevel.CRITICAL and h.icu_available > 0) or \
                      (severity != SeverityLevel.CRITICAL and h.general_available > 0)
        score = (min(dist / 50, 1.0) * 0.4) - (bed_score * 0.4) - (1.0 if severity_ok else 0.3) * 0.2
        scored.append({
            "hospital": h,
            "distance_km": round(dist, 2),
            "bed_score": round(bed_score, 2),
            "severity_match": severity_ok,
            "composite_score": round(score, 4)
        })
    return sorted(scored, key=lambda x: x["composite_score"])


# ── 3. PRIORITY QUEUE (MIN-HEAP) ─────────────────────
SEVERITY_PRIORITY = {
    SeverityLevel.CRITICAL: 1,
    SeverityLevel.SERIOUS:  2,
    SeverityLevel.MODERATE: 3,
    SeverityLevel.NORMAL:   4,
}

class EmergencyScheduler:
    """Min-Heap: CRITICAL (priority=1) always served before NORMAL (priority=4)."""
    def __init__(self):
        self._heap = []
        self._counter = 0

    def add(self, request_id: int, severity: SeverityLevel):
        heapq.heappush(self._heap, (SEVERITY_PRIORITY[severity], self._counter, request_id))
        self._counter += 1

    def pop_next(self) -> Optional[int]:
        return heapq.heappop(self._heap)[2] if self._heap else None

    def peek(self) -> Optional[int]:
        return self._heap[0][2] if self._heap else None

    def size(self) -> int:
        return len(self._heap)

    def all_ordered(self) -> list:
        return [item[2] for item in sorted(self._heap)]

emergency_scheduler = EmergencyScheduler()


# ── HELPER: Haversine Distance ────────────────────────
def haversine_distance(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))
