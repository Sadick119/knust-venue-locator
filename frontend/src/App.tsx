import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import {
  Bell,
  Building2,
  CalendarClock,
  Compass,
  LocateFixed,
  MapPin,
  MessageSquare,
  Navigation,
  Phone,
  Search,
  Send,
  Sparkles,
} from "lucide-react";
import {
  changeLectureVenue,
  createLecture,
  fetchBuildings,
  fetchHealth,
  fetchLectures,
  fetchRoute,
  fetchSmsLogs,
  fetchSubscriptions,
  fetchVenues,
  saveSubscription,
  sendDirectionsSms,
  sendInboundSms,
  triggerLectureReminder,
} from "./api";
import type {
  Building,
  HealthStatus,
  LectureSession,
  RouteResponse,
  SmsMessageLog,
  StudentSubscription,
  VenueRoom,
} from "./types";

type TabId = "map" | "buildings" | "timetable" | "sms";

export function App() {
  const [tab, setTab] = useState<TabId>("map");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [buildings, setBuildings] = useState<Building[]>([]);
  const [venues, setVenues] = useState<VenueRoom[]>([]);
  const [lectures, setLectures] = useState<LectureSession[]>([]);
  const [subscriptions, setSubscriptions] = useState<StudentSubscription[]>([]);
  const [smsLogs, setSmsLogs] = useState<SmsMessageLog[]>([]);

  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Navigation state
  const [searchQuery, setSearchQuery] = useState("");
  const [fromMode, setFromMode] = useState<"building" | "gps">("building");
  const [fromBuildingId, setFromBuildingId] = useState("unity-hall");
  const [gpsCoords, setGpsCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [selectedVenueId, setSelectedVenueId] = useState<number | null>(null);
  const [selectedBuildingId, setSelectedBuildingId] = useState<string>("bamfo-kwakye");
  const [route, setRoute] = useState<RouteResponse | null>(null);
  const [smsPhone, setSmsPhone] = useState("+233240000001");
  const [mapLayer, setMapLayer] = useState<"street" | "satellite">("street");

  const loadAll = useCallback(async () => {
    try {
      const [h, blds, vens, lecs, subs, logs] = await Promise.all([
        fetchHealth(),
        fetchBuildings(),
        fetchVenues(),
        fetchLectures(),
        fetchSubscriptions(),
        fetchSmsLogs(),
      ]);
      setHealth(h);
      setBuildings(blds);
      setVenues(vens);
      setLectures(lecs);
      setSubscriptions(subs);
      setSmsLogs(logs);
      setSelectedVenueId((prev) => prev ?? (vens[0]?.id ?? null));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load campus data.");
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const computeRouteNow = useCallback(async () => {
    if (selectedVenueId === null && !selectedBuildingId) return;
    try {
      const res = await fetchRoute({
        fromId: fromMode === "building" ? fromBuildingId : undefined,
        fromLat: fromMode === "gps" && gpsCoords ? gpsCoords.lat : undefined,
        fromLng: fromMode === "gps" && gpsCoords ? gpsCoords.lng : undefined,
        toVenueId: selectedVenueId ?? undefined,
        toBuildingId: selectedVenueId === null ? selectedBuildingId : undefined,
      });
      setRoute(res);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not calculate route.");
    }
  }, [fromMode, fromBuildingId, gpsCoords, selectedVenueId, selectedBuildingId]);

  useEffect(() => {
    if (buildings.length > 0 && (selectedVenueId !== null || selectedBuildingId)) {
      void computeRouteNow();
    }
  }, [buildings.length, selectedVenueId, selectedBuildingId, computeRouteNow]);

  const filteredVenues = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return venues;
    return venues.filter(
      (v) =>
        v.room_code.toLowerCase().includes(q) ||
        v.room_name.toLowerCase().includes(q) ||
        v.building_name.toLowerCase().includes(q)
    );
  }, [venues, searchQuery]);

  const activeBuilding = useMemo(() => {
    if (selectedVenueId !== null) {
      const v = venues.find((x) => x.id === selectedVenueId);
      if (v) return buildings.find((b) => b.id === v.building_id) ?? null;
    }
    return buildings.find((b) => b.id === selectedBuildingId) ?? null;
  }, [selectedVenueId, selectedBuildingId, venues, buildings]);

  const handleUseGps = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setGpsCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude });
        setFromMode("gps");
        setNotice("Using your live GPS coordinates for walking directions.");
      },
      () => {
        setError("Could not read GPS location. Select your starting hall/shuttle stop instead.");
      }
    );
  };

  const handleSendRouteSms = async () => {
    if (!smsPhone.trim()) return;
    try {
      await sendDirectionsSms({
        phone_number: smsPhone.trim(),
        from_id: fromMode === "building" ? fromBuildingId : undefined,
        from_lat: fromMode === "gps" && gpsCoords ? gpsCoords.lat : undefined,
        from_lng: fromMode === "gps" && gpsCoords ? gpsCoords.lng : undefined,
        to_venue_id: selectedVenueId ?? undefined,
        to_building_id: selectedVenueId === null ? selectedBuildingId : undefined,
      });
      setSmsLogs(await fetchSmsLogs());
      setNotice(`Directions SMS dispatched to ${smsPhone.trim()}. Check SMS Center to view.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to send SMS.");
    }
  };

  const navigateToVenue = (venueId: number) => {
    const v = venues.find((x) => x.id === venueId);
    if (v) setSelectedBuildingId(v.building_id);
    setSelectedVenueId(venueId);
    setTab("map");
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-badge">KNUST</div>
          <div>
            <h1>KNUST Venue Locator</h1>
            <p>
              Main Campus Map, Telecommunication Engineering Buildings &amp; First-Year Navigation
            </p>
          </div>
        </div>

        <nav className="nav-tabs">
          <button
            className={`nav-btn ${tab === "map" ? "active" : ""}`}
            onClick={() => setTab("map")}
          >
            <Compass size={15} /> Campus Map &amp; Directions
          </button>
          <button
            className={`nav-btn ${tab === "buildings" ? "active" : ""}`}
            onClick={() => setTab("buildings")}
          >
            <Building2 size={15} /> Telecom &amp; CoE Buildings
          </button>
          <button
            className={`nav-btn ${tab === "timetable" ? "active" : ""}`}
            onClick={() => setTab("timetable")}
          >
            <CalendarClock size={15} /> Timetable &amp; Alerts
          </button>
          <button
            className={`nav-btn ${tab === "sms" ? "active" : ""}`}
            onClick={() => setTab("sms")}
          >
            <MessageSquare size={15} /> SMS Center ({smsLogs.length})
          </button>
        </nav>
      </header>

      <nav className="bottom-nav" aria-label="Mobile navigation">
        <button
          className={`bottom-nav-btn ${tab === "map" ? "active" : ""}`}
          onClick={() => setTab("map")}
        >
          <Compass size={19} />
          <span>Map</span>
        </button>
        <button
          className={`bottom-nav-btn ${tab === "buildings" ? "active" : ""}`}
          onClick={() => setTab("buildings")}
        >
          <Building2 size={19} />
          <span>Buildings</span>
        </button>
        <button
          className={`bottom-nav-btn ${tab === "timetable" ? "active" : ""}`}
          onClick={() => setTab("timetable")}
        >
          <CalendarClock size={19} />
          <span>Classes</span>
        </button>
        <button
          className={`bottom-nav-btn ${tab === "sms" ? "active" : ""}`}
          onClick={() => setTab("sms")}
        >
          <MessageSquare size={19} />
          <span>SMS ({smsLogs.length})</span>
        </button>
      </nav>

      <main className="container">
        {notice && (
          <div className="banner-ok" style={{ display: "flex", justifyContent: "space-between" }}>
            <span>{notice}</span>
            <button className="btn btn-sm" onClick={() => setNotice(null)}>
              Dismiss
            </button>
          </div>
        )}
        {error && (
          <div className="banner-err" style={{ display: "flex", justifyContent: "space-between" }}>
            <span>{error}</span>
            <button className="btn btn-sm" onClick={() => setError(null)}>
              Dismiss
            </button>
          </div>
        )}

        <section className="stat-strip">
          <div className="stat-box">
            <div className="lbl">KNUST Landmarks</div>
            <div className="val">{buildings.length}</div>
          </div>
          <div className="stat-box">
            <div className="lbl">Mapped Lecture Rooms</div>
            <div className="val">{venues.length}</div>
          </div>
          <div className="stat-box">
            <div className="lbl">Year 1 Classes</div>
            <div className="val">{lectures.length}</div>
          </div>
          <div className="stat-box">
            <div className="lbl">SMS Subscribers</div>
            <div className="val">{subscriptions.length}</div>
          </div>
          <div className="stat-box">
            <div className="lbl">SMS Gateway Mode</div>
            <div className="val" style={{ fontSize: 15, color: "#0b5d3b", paddingTop: 4 }}>
              {health?.sms_provider.toUpperCase() ?? "SIMULATOR"}
            </div>
          </div>
        </section>

        {tab === "map" && (
          <>
            <section className="card">
              <div className="card-header">
                <h2 className="card-title">
                  <Navigation size={16} color="#0b5d3b" /> Find Lecture Venue &amp; Walking Route
                </h2>
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    className={`btn btn-sm ${mapLayer === "street" ? "btn-primary" : ""}`}
                    onClick={() => setMapLayer("street")}
                  >
                    Street Map
                  </button>
                  <button
                    className={`btn btn-sm ${mapLayer === "satellite" ? "btn-primary" : ""}`}
                    onClick={() => setMapLayer("satellite")}
                  >
                    Satellite View
                  </button>
                </div>
              </div>
              <div className="card-body">
                <div className="controls-grid">
                  <div className="field">
                    <label>Search Room, Course, or Building</label>
                    <div style={{ position: "relative" }}>
                      <Search
                        size={14}
                        style={{
                          position: "absolute",
                          left: 10,
                          top: "50%",
                          transform: "translateY(-50%)",
                          color: "#64748b",
                        }}
                      />
                      <input
                        className="input"
                        style={{ paddingLeft: 30 }}
                        placeholder="e.g. CE 204, BK FF1, Kumapley..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="field">
                    <label>Starting Point (Hall / Shuttle Stop / GPS)</label>
                    <div style={{ display: "flex", gap: 6 }}>
                      <select
                        className="select"
                        value={fromMode === "gps" ? "__gps__" : fromBuildingId}
                        onChange={(e) => {
                          if (e.target.value === "__gps__") {
                            handleUseGps();
                          } else {
                            setFromMode("building");
                            setFromBuildingId(e.target.value);
                          }
                        }}
                      >
                        {gpsCoords && <option value="__gps__">My Live GPS Position</option>}
                        {buildings.map((b) => (
                          <option key={b.id} value={b.id}>
                            {b.name}
                          </option>
                        ))}
                      </select>
                      <button
                        type="button"
                        className="btn btn-sm"
                        title="Use browser GPS location"
                        onClick={handleUseGps}
                      >
                        <LocateFixed size={14} /> GPS
                      </button>
                    </div>
                  </div>

                  <div className="field">
                    <label>Destination Lecture Room / Lab</label>
                    <select
                      className="select"
                      value={selectedVenueId ?? ""}
                      onChange={(e) => {
                        const vid = Number(e.target.value);
                        setSelectedVenueId(vid);
                        const v = venues.find((x) => x.id === vid);
                        if (v) setSelectedBuildingId(v.building_id);
                      }}
                    >
                      {filteredVenues.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.room_code} — {v.building_name} ({v.floor})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="field">
                    <label>Send Directions to Phone via SMS</label>
                    <div style={{ display: "flex", gap: 6 }}>
                      <input
                        className="input"
                        placeholder="+233..."
                        value={smsPhone}
                        onChange={(e) => setSmsPhone(e.target.value)}
                      />
                      <button
                        type="button"
                        className="btn btn-gold btn-sm"
                        onClick={() => void handleSendRouteSms()}
                      >
                        <Send size={13} /> SMS
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            <section className="map-layout">
              <div className="card">
                <div className="card-header">
                  <h3 className="card-title">
                    <MapPin size={16} color="#0b5d3b" /> KNUST Main Campus Interactive Map
                  </h3>
                  <span className="badge badge-green">
                    College of Engineering &amp; Main Campus
                  </span>
                </div>
                <KnustLeafletMap
                  buildings={buildings}
                  selectedBuildingId={activeBuilding?.id ?? null}
                  route={route}
                  layer={mapLayer}
                  onSelectBuilding={(bid) => {
                    setSelectedBuildingId(bid);
                    const firstRoom = venues.find((v) => v.building_id === bid);
                    setSelectedVenueId(firstRoom ? firstRoom.id : null);
                  }}
                />
              </div>

              <div className="card">
                <div className="card-header">
                  <h3 className="card-title">
                    <Compass size={16} color="#d97706" /> Turn-by-Turn Directions &amp; Building Guide
                  </h3>
                  {route && (
                    <span className="badge badge-amber">
                      Leave {route.total_leave_ahead_minutes} min before class
                    </span>
                  )}
                </div>
                <div className="card-body" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  {activeBuilding?.image_url && (
                    <img
                      src={activeBuilding.image_url}
                      alt={activeBuilding.name}
                      className="building-photo"
                    />
                  )}

                  {route && (
                    <>
                      <div className="stat-strip">
                        <div className="stat-box">
                          <div className="lbl">Distance</div>
                          <div className="val">{route.total_distance_meters} m</div>
                        </div>
                        <div className="stat-box">
                          <div className="lbl">Walk Time</div>
                          <div className="val">{route.estimated_walk_minutes} min</div>
                        </div>
                        <div className="stat-box">
                          <div className="lbl">Buffer (+10m)</div>
                          <div className="val" style={{ color: "#0b5d3b" }}>
                            {route.total_leave_ahead_minutes} min
                          </div>
                        </div>
                      </div>

                      <div
                        style={{
                          padding: "10px 12px",
                          borderRadius: 10,
                          background: "#fef3c7",
                          border: "1px solid #fcd34d",
                          color: "#92400e",
                          fontSize: 13,
                        }}
                      >
                        <strong>Visual Landmark Cue:</strong> {route.visual_cue}
                      </div>

                      <ol className="step-list">
                        {route.steps.map((s, idx) => (
                          <li key={idx} className="step-item">
                            <span className="step-num">{idx + 1}</span>
                            <div>
                              <div style={{ fontWeight: 600 }}>{s.instruction}</div>
                              <div style={{ fontSize: 12, color: "#64748b", marginTop: 2 }}>
                                {s.distance_meters}m (~{s.duration_minutes} min)
                              </div>
                            </div>
                          </li>
                        ))}
                      </ol>
                    </>
                  )}
                </div>
              </div>
            </section>
          </>
        )}

        {tab === "buildings" && (
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">
                <Building2 size={17} color="#0b5d3b" /> Telecommunication Engineering &amp; College
                of Engineering Buildings
              </h2>
            </div>
            <div className="card-body">
              <div className="gallery-grid">
                {buildings
                  .filter((b) => b.image_url)
                  .map((b) => {
                    const bRooms = venues.filter((v) => v.building_id === b.id);
                    return (
                      <div key={b.id} className="card">
                        {b.image_url && (
                          <img src={b.image_url} alt={b.name} className="building-photo" />
                        )}
                        <div className="card-body" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                            <strong style={{ fontSize: 15 }}>{b.name}</strong>
                            <span className="badge badge-green">{b.short_code}</span>
                          </div>
                          <div style={{ fontSize: 12, color: "#475569" }}>{b.description}</div>
                          <div
                            style={{
                              fontSize: 12,
                              background: "#f8fafc",
                              padding: "8px 10px",
                              borderRadius: 8,
                              border: "1px solid #e2e8f0",
                            }}
                          >
                            <strong>How to spot it:</strong> {b.visual_cue}
                          </div>
                          <div style={{ fontSize: 12 }}>
                            <strong>Rooms:</strong>{" "}
                            {bRooms.map((r) => r.room_code).join(", ") || "General"}
                          </div>
                          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                            {bRooms.map((r) => (
                              <button
                                key={r.id}
                                className="btn btn-sm btn-primary"
                                onClick={() => navigateToVenue(r.id)}
                              >
                                <Navigation size={12} /> Go to {r.room_code}
                              </button>
                            ))}
                          </div>
                        </div>
                      </div>
                    );
                  })}
              </div>
            </div>
          </section>
        )}

        {tab === "timetable" && (
          <TimetablePanel
            lectures={lectures}
            venues={venues}
            onNavigate={navigateToVenue}
            onRefresh={loadAll}
            onNotify={setNotice}
            onError={setError}
          />
        )}

        {tab === "sms" && (
          <SmsCenterPanel
            buildings={buildings}
            subscriptions={subscriptions}
            smsLogs={smsLogs}
            onRefresh={loadAll}
            onNotify={setNotice}
            onError={setError}
          />
        )}
      </main>
    </div>
  );
}

interface MapProps {
  buildings: Building[];
  selectedBuildingId: string | null;
  route: RouteResponse | null;
  layer: "street" | "satellite";
  onSelectBuilding: (buildingId: string) => void;
}

function KnustLeafletMap({
  buildings,
  selectedBuildingId,
  route,
  layer,
  onSelectBuilding,
}: MapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const overlayRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current).setView([6.6745, -1.5695], 16);
    const overlays = L.layerGroup().addTo(map);
    mapRef.current = map;
    overlayRef.current = overlays;

    return () => {
      map.remove();
      mapRef.current = null;
      tileRef.current = null;
      overlayRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (tileRef.current) {
      map.removeLayer(tileRef.current);
    }
    const url =
      layer === "satellite"
        ? "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        : "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
    const attribution =
      layer === "satellite"
        ? "Tiles &copy; Esri"
        : "&copy; OpenStreetMap contributors";
    tileRef.current = L.tileLayer(url, { attribution, maxZoom: 19 }).addTo(map);
  }, [layer]);

  useEffect(() => {
    const map = mapRef.current;
    const group = overlayRef.current;
    if (!map || !group) return;
    group.clearLayers();

    buildings.forEach((b) => {
      const isSelected = b.id === selectedBuildingId;
      const color =
        isSelected
          ? "#d97706"
          : b.category === "engineering" || b.category === "auditorium"
          ? "#0b5d3b"
          : "#1d4ed8";

      const marker = L.circleMarker([b.latitude, b.longitude], {
        radius: isSelected ? 10 : 7,
        color: "#ffffff",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      }).addTo(group);

      marker.bindTooltip(`${b.short_code}: ${b.name}`, {
        direction: "top",
        offset: [0, -6],
      });
      marker.on("click", () => onSelectBuilding(b.id));
    });

    if (route && route.polyline.length >= 2) {
      const line = L.polyline(route.polyline, {
        color: "#0b5d3b",
        weight: 5,
        dashArray: "8, 8",
      }).addTo(group);
      map.fitBounds(line.getBounds().pad(0.25));
    }
  }, [buildings, selectedBuildingId, route, onSelectBuilding]);

  return <div ref={containerRef} className="leaflet-box" />;
}

function TimetablePanel({
  lectures,
  venues,
  onNavigate,
  onRefresh,
  onNotify,
  onError,
}: {
  lectures: LectureSession[];
  venues: VenueRoom[];
  onNavigate: (venueId: number) => void;
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onError: (msg: string) => void;
}) {
  const [editingId, setEditingId] = useState<number | null>(null);
  const [newVenueId, setNewVenueId] = useState<number>(venues[0]?.id ?? 1);
  const [changeNote, setChangeNote] = useState("");

  // Add class form
  const [courseCode, setCourseCode] = useState("");
  const [courseTitle, setCourseTitle] = useState("");
  const [day, setDay] = useState("Monday");
  const [startTime, setStartTime] = useState("14:00");
  const [endTime, setEndTime] = useState("16:00");
  const [lecturer, setLecturer] = useState("");
  const [venueId, setVenueId] = useState<number>(venues[0]?.id ?? 1);

  const handleTrigger = async (lec: LectureSession) => {
    try {
      const res = await triggerLectureReminder(lec.id);
      await onRefresh();
      onNotify(`Sent ${res.sent_count} SMS reminder(s) for ${lec.course_code} (${lec.room_code}).`);
    } catch (e) {
      onError(e instanceof Error ? e.message : "Failed to send reminders.");
    }
  };

  const handleSaveVenueChange = async (lecId: number) => {
    try {
      const res = await changeLectureVenue(lecId, newVenueId, changeNote, true);
      setEditingId(null);
      setChangeNote("");
      await onRefresh();
      onNotify(
        `Updated venue for ${res.lecture.course_code} to ${res.lecture.room_code} and sent ${res.sms_sent} urgent SMS alert(s).`
      );
    } catch (e) {
      onError(e instanceof Error ? e.message : "Failed to update venue.");
    }
  };

  const handleAddLecture = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!courseCode.trim() || !courseTitle.trim()) return;
    try {
      await createLecture({
        course_code: courseCode.trim(),
        course_title: courseTitle.trim(),
        day_of_week: day,
        start_time: startTime,
        end_time: endTime,
        lecturer: lecturer.trim(),
        venue_id: venueId,
      });
      setCourseCode("");
      setCourseTitle("");
      setLecturer("");
      await onRefresh();
      onNotify("Added new class to timetable.");
    } catch (err) {
      onError(err instanceof Error ? err.message : "Failed to add lecture.");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <section className="card">
        <div className="card-header">
          <h2 className="card-title">
            <CalendarClock size={17} color="#0b5d3b" /> First-Year Telecom Engineering Timetable
            &amp; Venue Alerts
          </h2>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Course</th>
                <th>Day &amp; Time</th>
                <th>Current Venue</th>
                <th>Building &amp; Floor</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {lectures.map((lec) => (
                <tr key={lec.id}>
                  <td>
                    <strong>{lec.course_code}</strong>
                    <div style={{ fontSize: 12, color: "#475569" }}>{lec.course_title}</div>
                    {lec.lecturer && (
                      <div style={{ fontSize: 11, color: "#64748b" }}>{lec.lecturer}</div>
                    )}
                  </td>
                  <td>
                    <strong>{lec.day_of_week}</strong>
                    <div style={{ fontSize: 12 }}>
                      {lec.start_time} – {lec.end_time}
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-blue">{lec.room_code}</span>
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{lec.building_name}</div>
                    <div style={{ fontSize: 12, color: "#64748b" }}>{lec.floor}</div>
                  </td>
                  <td>
                    {lec.venue_changed ? (
                      <span className="badge badge-amber">
                        Venue Changed {lec.change_note ? `(${lec.change_note})` : ""}
                      </span>
                    ) : (
                      <span className="badge badge-green">Scheduled</span>
                    )}
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      <button
                        className="btn btn-sm btn-primary"
                        onClick={() => onNavigate(lec.venue_id)}
                      >
                        <Navigation size={12} /> Directions
                      </button>
                      <button
                        className="btn btn-sm btn-gold"
                        onClick={() => void handleTrigger(lec)}
                      >
                        <Bell size={12} /> Send SMS Reminder
                      </button>
                      <button
                        className="btn btn-sm"
                        onClick={() => {
                          setEditingId(lec.id);
                          setNewVenueId(lec.venue_id);
                        }}
                      >
                        Change Venue
                      </button>
                    </div>
                    {editingId === lec.id && (
                      <div
                        style={{
                          marginTop: 8,
                          padding: 8,
                          background: "#fef3c7",
                          borderRadius: 8,
                          display: "flex",
                          gap: 6,
                          flexWrap: "wrap",
                        }}
                      >
                        <select
                          className="select"
                          style={{ width: 210 }}
                          value={newVenueId}
                          onChange={(e) => setNewVenueId(Number(e.target.value))}
                        >
                          {venues.map((v) => (
                            <option key={v.id} value={v.id}>
                              {v.room_code} ({v.building_name})
                            </option>
                          ))}
                        </select>
                        <input
                          className="input"
                          style={{ width: 170 }}
                          placeholder="Reason (e.g. Lab maintenance)"
                          value={changeNote}
                          onChange={(e) => setChangeNote(e.target.value)}
                        />
                        <button
                          className="btn btn-sm btn-primary"
                          onClick={() => void handleSaveVenueChange(lec.id)}
                        >
                          Save &amp; Alert SMS
                        </button>
                        <button className="btn btn-sm" onClick={() => setEditingId(null)}>
                          Cancel
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="timetable-mobile-list">
          {lectures.map((lec) => (
            <div key={`m-${lec.id}`} className="lecture-mobile-card">
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "flex-start" }}>
                <div>
                  <strong style={{ fontSize: 15 }}>{lec.course_code}</strong>
                  <div style={{ fontSize: 13, color: "#334155" }}>{lec.course_title}</div>
                  {lec.lecturer && (
                    <div style={{ fontSize: 12, color: "#64748b" }}>{lec.lecturer}</div>
                  )}
                </div>
                <span className="badge badge-blue">{lec.room_code}</span>
              </div>

              <div style={{ fontSize: 12, color: "#334155" }}>
                <strong>{lec.day_of_week}</strong> · {lec.start_time} – {lec.end_time}
              </div>
              <div style={{ fontSize: 12, color: "#475569" }}>
                {lec.building_name} ({lec.floor})
              </div>

              <div>
                {lec.venue_changed ? (
                  <span className="badge badge-amber">
                    Venue Changed {lec.change_note ? `(${lec.change_note})` : ""}
                  </span>
                ) : (
                  <span className="badge badge-green">Scheduled</span>
                )}
              </div>

              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                <button
                  className="btn btn-sm btn-primary"
                  onClick={() => onNavigate(lec.venue_id)}
                >
                  <Navigation size={13} /> Directions
                </button>
                <button
                  className="btn btn-sm btn-gold"
                  onClick={() => void handleTrigger(lec)}
                >
                  <Bell size={13} /> SMS Alert
                </button>
                <button
                  className="btn btn-sm"
                  onClick={() => {
                    setEditingId(lec.id);
                    setNewVenueId(lec.venue_id);
                  }}
                >
                  Change Venue
                </button>
              </div>

              {editingId === lec.id && (
                <div
                  style={{
                    padding: 8,
                    background: "#fef3c7",
                    borderRadius: 8,
                    display: "flex",
                    flexDirection: "column",
                    gap: 6,
                  }}
                >
                  <select
                    className="select"
                    value={newVenueId}
                    onChange={(e) => setNewVenueId(Number(e.target.value))}
                  >
                    {venues.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.room_code} ({v.building_name})
                      </option>
                    ))}
                  </select>
                  <input
                    className="input"
                    placeholder="Reason (e.g. Lab maintenance)"
                    value={changeNote}
                    onChange={(e) => setChangeNote(e.target.value)}
                  />
                  <div style={{ display: "flex", gap: 6 }}>
                    <button
                      className="btn btn-sm btn-primary"
                      onClick={() => void handleSaveVenueChange(lec.id)}
                    >
                      Save &amp; Alert SMS
                    </button>
                    <button className="btn btn-sm" onClick={() => setEditingId(null)}>
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      <section className="card">
        <div className="card-header">
          <h3 className="card-title">
            <Sparkles size={16} color="#0b5d3b" /> Add New Class Session
          </h3>
        </div>
        <form className="card-body" onSubmit={handleAddLecture}>
          <div className="controls-grid">
            <div className="field">
              <label>Course Code</label>
              <input
                className="input"
                placeholder="e.g. TE 155"
                value={courseCode}
                onChange={(e) => setCourseCode(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label>Course Title</label>
              <input
                className="input"
                placeholder="e.g. Digital Electronics"
                value={courseTitle}
                onChange={(e) => setCourseTitle(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label>Day</label>
              <select className="select" value={day} onChange={(e) => setDay(e.target.value)}>
                {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"].map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Time (Start – End)</label>
              <div style={{ display: "flex", gap: 6 }}>
                <input
                  type="time"
                  className="input"
                  value={startTime}
                  onChange={(e) => setStartTime(e.target.value)}
                />
                <input
                  type="time"
                  className="input"
                  value={endTime}
                  onChange={(e) => setEndTime(e.target.value)}
                />
              </div>
            </div>
            <div className="field">
              <label>Venue Room</label>
              <select
                className="select"
                value={venueId}
                onChange={(e) => setVenueId(Number(e.target.value))}
              >
                {venues.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.room_code} — {v.building_name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Lecturer</label>
              <input
                className="input"
                placeholder="e.g. Dr. Mensah"
                value={lecturer}
                onChange={(e) => setLecturer(e.target.value)}
              />
            </div>
          </div>
          <div style={{ marginTop: 12 }}>
            <button type="submit" className="btn btn-primary">
              Add Class to Timetable
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function SmsCenterPanel({
  buildings,
  subscriptions,
  smsLogs,
  onRefresh,
  onNotify,
  onError,
}: {
  buildings: Building[];
  subscriptions: StudentSubscription[];
  smsLogs: SmsMessageLog[];
  onRefresh: () => Promise<void>;
  onNotify: (msg: string) => void;
  onError: (msg: string) => void;
}) {
  const [studentName, setStudentName] = useState("");
  const [indexNumber, setIndexNumber] = useState("");
  const [phone, setPhone] = useState("+233");
  const [originId, setOriginId] = useState("unity-hall");
  const [leadMinutes, setLeadMinutes] = useState(30);

  const [simPhone, setSimPhone] = useState("+233240000001");
  const [simMessage, setSimMessage] = useState("DIR CONTI TO CE 204");
  const [sendingSim, setSendingSim] = useState(false);

  const handleSubscribe = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await saveSubscription({
        student_name: studentName.trim(),
        index_number: indexNumber.trim(),
        phone_number: phone.trim(),
        program: "BSc. Telecommunication Engineering",
        year_level: 1,
        origin_building_id: originId,
        lead_minutes: leadMinutes,
      });
      setStudentName("");
      setIndexNumber("");
      await onRefresh();
      onNotify("Student registered for pre-class & venue-change SMS alerts!");
    } catch (err) {
      onError(err instanceof Error ? err.message : "Failed to subscribe.");
    }
  };

  const handleSimSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!simMessage.trim()) return;
    setSendingSim(true);
    try {
      await sendInboundSms(simPhone.trim(), simMessage.trim());
      setSimMessage("");
      await onRefresh();
    } catch (err) {
      onError(err instanceof Error ? err.message : "SMS simulation failed.");
    } finally {
      setSendingSim(false);
    }
  };

  return (
    <div className="sms-grid">
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Bell size={16} color="#0b5d3b" /> First-Year SMS Alert Subscription
            </h2>
          </div>
          <form className="card-body" onSubmit={handleSubscribe} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="field">
              <label>Student Name</label>
              <input
                className="input"
                placeholder="e.g. Ama Serwaa"
                value={studentName}
                onChange={(e) => setStudentName(e.target.value)}
                required
              />
            </div>
            <div className="controls-grid">
              <div className="field">
                <label>Index Number</label>
                <input
                  className="input"
                  placeholder="2091XXXX"
                  value={indexNumber}
                  onChange={(e) => setIndexNumber(e.target.value)}
                  required
                />
              </div>
              <div className="field">
                <label>Phone Number (Ghana)</label>
                <input
                  className="input"
                  placeholder="+23324XXXXXXX"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  required
                />
              </div>
            </div>
            <div className="controls-grid">
              <div className="field">
                <label>Default Hall / Starting Point</label>
                <select
                  className="select"
                  value={originId}
                  onChange={(e) => setOriginId(e.target.value)}
                >
                  {buildings.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Alert Lead Time</label>
                <select
                  className="select"
                  value={leadMinutes}
                  onChange={(e) => setLeadMinutes(Number(e.target.value))}
                >
                  <option value={30}>30 minutes before class</option>
                  <option value={45}>45 minutes before class</option>
                  <option value={60}>60 minutes before class</option>
                </select>
              </div>
            </div>
            <button type="submit" className="btn btn-primary">
              Subscribe for SMS Alerts
            </button>
          </form>
        </section>

        <section className="card">
          <div className="card-header">
            <h3 className="card-title">Subscribed Students ({subscriptions.length})</h3>
          </div>
          <div className="card-body" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {subscriptions.map((s) => (
              <div
                key={s.id}
                style={{
                  padding: "8px 10px",
                  borderRadius: 8,
                  background: "#f8fafc",
                  border: "1px solid #e2e8f0",
                  fontSize: 12,
                }}
              >
                <strong>{s.student_name}</strong> ({s.index_number}) — {s.phone_number}
                <div style={{ color: "#64748b" }}>
                  Origin: {s.origin_building_id} | Alert: {s.lead_minutes}m before class
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="card">
        <div className="card-header">
          <h2 className="card-title">
            <Phone size={16} color="#d97706" /> Feature-Phone SMS Simulator &amp; Outbox Log
          </h2>
        </div>
        <div className="card-body" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {["LOC CE 204", "DIR CONTI TO BK FF1", "NEXT", "HELP"].map((cmd) => (
              <button
                key={cmd}
                type="button"
                className="btn btn-sm"
                onClick={() => setSimMessage(cmd)}
              >
                {cmd}
              </button>
            ))}
          </div>

          <form onSubmit={handleSimSend} className="sim-form">
            <input
              className="input"
              value={simPhone}
              onChange={(e) => setSimPhone(e.target.value)}
            />
            <input
              className="input"
              placeholder="Type SMS command (e.g. DIR CONTI TO KUMAPLEY)..."
              value={simMessage}
              onChange={(e) => setSimMessage(e.target.value)}
            />
            <button type="submit" className="btn btn-gold" disabled={sendingSim}>
              <Send size={14} /> Send SMS
            </button>
          </form>

          <div className="phone-sim" style={{ maxHeight: 460, overflowY: "auto" }}>
            {smsLogs.length === 0 ? (
              <div style={{ color: "#94a3b8", fontSize: 13 }}>
                No SMS messages yet. Try clicking a command above or triggering a class reminder.
              </div>
            ) : (
              smsLogs.map((m) => (
                <div key={m.id} className={`sms-bubble ${m.direction}`}>
                  <div style={{ fontSize: 11, opacity: 0.78, marginBottom: 4 }}>
                    {m.direction === "inbound" ? "STUDENT → SYSTEM" : "SYSTEM → STUDENT"} |{" "}
                    {m.phone_number} | {m.category} ({m.status})
                  </div>
                  <div style={{ whiteSpace: "pre-wrap" }}>{m.message_body}</div>
                </div>
              ))
            )}
          </div>
        </div>
      </section>
    </div>
  );
}

export default App;
