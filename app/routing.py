from __future__ import annotations

import heapq
import math
from typing import Optional

from app import db
from app.models import Building, RouteResponse, RouteStep, VenueRoom

# Average first-year walking pace on campus (~75 meters/minute)
WALK_METERS_PER_MIN = 75.0


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def find_nearest_building(lat: float, lng: float, buildings: list[Building]) -> Building:
    return min(
        buildings,
        key=lambda b: haversine_meters(lat, lng, b.latitude, b.longitude),
    )


def _build_graph(
    buildings_by_id: dict[str, Building],
) -> dict[str, list[tuple[str, float, str]]]:
    adj: dict[str, list[tuple[str, float, str]]] = {bid: [] for bid in buildings_by_id}
    for src, dst, hint in db.WALKWAY_EDGES:
        if src not in buildings_by_id or dst not in buildings_by_id:
            continue
        b1 = buildings_by_id[src]
        b2 = buildings_by_id[dst]
        dist = haversine_meters(b1.latitude, b1.longitude, b2.latitude, b2.longitude)
        adj[src].append((dst, dist, hint))
        reverse_hint = f"Walk back along the walkway from {b1.short_code} toward {b2.name}."
        # Provide clear directional copy on reverse edges
        if src == "bamfo-kwakye" and dst == "kumapley-auditorium":
            reverse_hint = "Walk west across the paved forecourt past Wuddah-Martey Close to the Bamfo-Kwakye Building (Aeroplane Block)."
        elif src == "engineering-gate" and dst == "bamfo-kwakye":
            reverse_hint = "Walk northwest out past the green lawn toward the College of Engineering Shuttle Stop."
        else:
            reverse_hint = f"Walk from {b2.name} toward {b1.name}."
        adj[dst].append((src, dist, reverse_hint))
    return adj


def compute_walking_route(
    *,
    from_building_id: Optional[str] = None,
    from_lat: Optional[float] = None,
    from_lng: Optional[float] = None,
    to_venue: Optional[VenueRoom] = None,
    to_building: Optional[Building] = None,
) -> RouteResponse:
    buildings = db.list_buildings()
    by_id = {b.id: b for b in buildings}

    if to_venue is not None:
        dest_building = by_id[to_venue.building_id]
        dest_name = f"{to_venue.room_code} — {dest_building.name}"
        room_code = to_venue.room_code
        floor = to_venue.floor
        directions_inside = to_venue.directions_inside
    elif to_building is not None:
        dest_building = to_building
        dest_name = to_building.name
        room_code = None
        floor = to_building.floors
        directions_inside = None
    else:
        raise ValueError("Destination building or venue is required.")

    gps_prefix_step: Optional[RouteStep] = None
    if from_building_id and from_building_id in by_id:
        start_building = by_id[from_building_id]
        origin_name = start_building.name
    elif from_lat is not None and from_lng is not None:
        start_building = find_nearest_building(from_lat, from_lng, buildings)
        snap_dist = int(round(haversine_meters(from_lat, from_lng, start_building.latitude, start_building.longitude)))
        origin_name = f"Your GPS Location (near {start_building.name})"
        if snap_dist > 15:
            gps_prefix_step = RouteStep(
                instruction=f"Walk from your current GPS position to {start_building.name}.",
                distance_meters=snap_dist,
                duration_minutes=round(max(0.5, snap_dist / WALK_METERS_PER_MIN), 1),
                landmark=start_building.short_code,
                latitude=start_building.latitude,
                longitude=start_building.longitude,
            )
    else:
        start_building = by_id["engineering-gate"]
        origin_name = start_building.name

    adj = _build_graph(by_id)
    dist_map: dict[str, float] = {bid: float("inf") for bid in by_id}
    prev_node: dict[str, Optional[tuple[str, float, str]]] = {bid: None for bid in by_id}
    dist_map[start_building.id] = 0.0
    pq: list[tuple[float, str]] = [(0.0, start_building.id)]

    while pq:
        curr_d, u = heapq.heappop(pq)
        if curr_d > dist_map[u]:
            continue
        if u == dest_building.id:
            break
        for v, w, hint in adj[u]:
            nd = curr_d + w
            if nd < dist_map[v]:
                dist_map[v] = nd
                prev_node[v] = (u, w, hint)
                heapq.heappush(pq, (nd, v))

    # Reconstruct node path
    path_edges: list[tuple[str, str, float, str]] = []
    cur = dest_building.id
    while prev_node[cur] is not None:
        p, w, hint = prev_node[cur]  # type: ignore[misc]
        path_edges.append((p, cur, w, hint))
        cur = p
    path_edges.reverse()

    polyline: list[list[float]] = []
    if from_lat is not None and from_lng is not None and gps_prefix_step is not None:
        polyline.append([from_lat, from_lng])
    polyline.append([start_building.latitude, start_building.longitude])

    steps: list[RouteStep] = []
    if gps_prefix_step is not None:
        steps.append(gps_prefix_step)

    total_m = gps_prefix_step.distance_meters if gps_prefix_step else 0
    for _, dst_id, w, hint in path_edges:
        dst_b = by_id[dst_id]
        step_m = max(10, int(round(w)))
        total_m += step_m
        polyline.append([dst_b.latitude, dst_b.longitude])
        steps.append(
            RouteStep(
                instruction=hint,
                distance_meters=step_m,
                duration_minutes=round(max(0.3, step_m / WALK_METERS_PER_MIN), 1),
                landmark=dst_b.name,
                latitude=dst_b.latitude,
                longitude=dst_b.longitude,
            )
        )

    if not steps:
        steps.append(
            RouteStep(
                instruction=f"You are already at {dest_building.name}.",
                distance_meters=0,
                duration_minutes=0.0,
                landmark=dest_building.name,
                latitude=dest_building.latitude,
                longitude=dest_building.longitude,
            )
        )

    if directions_inside:
        steps.append(
            RouteStep(
                instruction=f"Inside {dest_building.short_code} ({floor}): {directions_inside}",
                distance_meters=20,
                duration_minutes=1.0,
                landmark=room_code or dest_building.short_code,
                latitude=dest_building.latitude,
                longitude=dest_building.longitude,
            )
        )
        total_m += 20

    walk_minutes = max(1, math.ceil(total_m / WALK_METERS_PER_MIN)) if total_m > 0 else 1
    buffer_min = 10
    leave_ahead = walk_minutes + buffer_min

    # Build concise SMS summary (< 300 chars when possible)
    key_landmarks = " -> ".join(
        [start_building.short_code]
        + [by_id[dst_id].short_code for _, dst_id, _, _ in path_edges]
    )
    room_part = f" ({room_code}, {floor})" if room_code else ""
    inside_part = f" Room: {directions_inside}" if directions_inside else ""
    sms_summary = (
        f"KNUST Route to {dest_building.short_code}{room_part}: "
        f"{total_m}m (~{walk_minutes} min walk). "
        f"Path: {key_landmarks}. "
        f"Cue: {dest_building.visual_cue}{inside_part}"
    )

    return RouteResponse(
        origin_name=origin_name,
        destination_name=dest_name,
        destination_room_code=room_code,
        destination_floor=floor,
        directions_inside=directions_inside,
        visual_cue=dest_building.visual_cue,
        image_url=dest_building.image_url,
        total_distance_meters=total_m,
        estimated_walk_minutes=walk_minutes,
        recommended_buffer_minutes=buffer_min,
        total_leave_ahead_minutes=leave_ahead,
        polyline=polyline,
        steps=steps,
        sms_summary=sms_summary,
    )
