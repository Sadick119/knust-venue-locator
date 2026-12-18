# KNUST First-Year Lecture Venue Locator & SMS Notification System

Web + SMS navigation and lecture-alert system built for first-year students at **Kwame Nkrumah University of Science and Technology (KNUST)**, featuring the **Main Campus** and **College of Engineering / Telecommunication Engineering** buildings.

## Features
- **Interactive KNUST Main Campus Map** (OpenStreetMap + Satellite toggle via Leaflet) with real GPS coordinates for College of Engineering buildings, campus halls, library, and shuttle stops.
- **Building Photo & Landmark Guide** with photos of Caesar Building, Bamfo-Kwakye ("Aeroplane Block"), Kumapley Auditorium, Petroleum Building, and New Engineering & Telecom Labs Annex, plus floor & indoor room directions.
- **Turn-by-Turn Walking Directions & Early-Arrival Buffer** (`Dijkstra` shortest-path campus walkway routing + GPS origin support + `+10 min` buffer).
- **Timetable & Urgent Venue-Change SMS Alerts** — changing a lecture venue automatically notifies subscribed first-year students.
- **Feature-Phone SMS Query Support** — works even without internet/smartphones using SMS commands (`LOC CE 204`, `DIR CONTI TO BK FF1`, `NEXT`, `HELP`) in built-in Simulator mode or live Ghana SMS gateways (**Arkesel**, **Hubtel**, **Twilio**).

## Run Locally (Port 8001)

```powershell
cd knust-venue-locator
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8001
```

Open `http://127.0.0.1:8001`.

## Deploy on Render (Live HTTPS Link)

1. Sign in to [Render](https://dashboard.render.com) with GitHub (**Sadick119**).
2. Click **New + → Blueprint** and select **`Sadick119/knust-venue-locator`**.
3. Click **Apply** (no API key is required — `SMS_PROVIDER=simulator` works out of the box; you can optionally set `SMS_PROVIDER=arkesel` + `ARKESEL_API_KEY` later for real Ghana SMS delivery).
4. Once live, Render gives you a permanent **`https://knust-venue-locator.onrender.com`** link that works on phones and desktop browsers over HTTPS (including browser GPS location!).
