from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import db, routing, sms_service
from app.models import (
    Building,
    InboundSmsRequest,
    LectureCreate,
    LectureSession,
    LectureVenueChangeRequest,
    RouteResponse,
    SendDirectionsSmsRequest,
    SmsMessageLog,
    StudentSubscription,
    StudentSubscriptionCreate,
    TriggerReminderRequest,
    VenueRoom,
)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="KNUST First-Year Lecture Venue Locator & SMS Notification System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "campus": "KNUST Main Campus, Kumasi",
        "sms_provider": sms_service.get_sms_provider(),
        "buildings_count": len(db.list_buildings()),
        "venues_count": len(db.list_venues()),
    }


@app.get("/api/buildings", response_model=list[Building])
def list_buildings() -> list[Building]:
    return db.list_buildings()


@app.get("/api/venues", response_model=list[VenueRoom])
def list_venues(
    search: Optional[str] = Query(default=None),
    building_id: Optional[str] = Query(default=None),
) -> list[VenueRoom]:
    return db.list_venues(search=search, building_id=building_id)


@app.get("/api/route", response_model=RouteResponse)
def get_route(
    from_id: Optional[str] = Query(default=None),
    from_lat: Optional[float] = Query(default=None),
    from_lng: Optional[float] = Query(default=None),
    to_venue_id: Optional[int] = Query(default=None),
    to_building_id: Optional[str] = Query(default=None),
) -> RouteResponse:
    venue = db.get_venue(to_venue_id) if to_venue_id is not None else None
    building = db.get_building(to_building_id) if to_building_id else None
    if venue is None and building is None:
        raise HTTPException(status_code=404, detail="Destination venue or building not found.")
    return routing.compute_walking_route(
        from_building_id=from_id,
        from_lat=from_lat,
        from_lng=from_lng,
        to_venue=venue,
        to_building=building,
    )


@app.get("/api/lectures", response_model=list[LectureSession])
def list_lectures(
    day: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
) -> list[LectureSession]:
    return db.list_lectures(day=day, search=search)


@app.post("/api/lectures", response_model=LectureSession)
def create_lecture(payload: LectureCreate) -> LectureSession:
    if db.get_venue(payload.venue_id) is None:
        raise HTTPException(status_code=404, detail="Selected venue does not exist.")
    return db.create_lecture(payload)


@app.patch("/api/lectures/{lecture_id}/venue")
def change_lecture_venue(
    lecture_id: int, payload: LectureVenueChangeRequest
) -> dict[str, object]:
    if db.get_venue(payload.new_venue_id) is None:
        raise HTTPException(status_code=404, detail="New venue does not exist.")
    updated = db.update_lecture_venue(
        lecture_id, payload.new_venue_id, payload.change_note
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Lecture not found.")

    sent_logs: list[SmsMessageLog] = []
    if payload.notify_sms:
        sent_logs = sms_service.send_lecture_reminder_to_subscribers(
            updated,
            custom_note=payload.change_note,
            category="venue_change",
        )
    return {"lecture": updated, "sms_sent": len(sent_logs)}


@app.get("/api/subscriptions", response_model=list[StudentSubscription])
def list_subscriptions() -> list[StudentSubscription]:
    return db.list_subscriptions()


@app.post("/api/subscriptions", response_model=StudentSubscription)
def register_subscription(payload: StudentSubscriptionCreate) -> StudentSubscription:
    sub = db.upsert_subscription(payload)
    welcome = (
        f"Welcome {sub.student_name} ({sub.index_number})! You are subscribed to KNUST "
        f"{sub.program} Year {sub.year_level} lecture venue alerts ({sub.lead_minutes}m prior). "
        f"Text LOC <ROOM> or DIR <HALL> TO <ROOM> anytime."
    )
    sms_service.dispatch_sms(
        phone_number=sub.phone_number,
        message=welcome,
        category="welcome",
    )
    return sub


@app.post("/api/sms/send-directions", response_model=SmsMessageLog)
def send_directions_sms(payload: SendDirectionsSmsRequest) -> SmsMessageLog:
    venue = db.get_venue(payload.to_venue_id) if payload.to_venue_id is not None else None
    building = db.get_building(payload.to_building_id) if payload.to_building_id else None
    if venue is None and building is None:
        raise HTTPException(status_code=404, detail="Destination venue or building not found.")
    route = routing.compute_walking_route(
        from_building_id=payload.from_id,
        from_lat=payload.from_lat,
        from_lng=payload.from_lng,
        to_venue=venue,
        to_building=building,
    )
    return sms_service.dispatch_sms(
        phone_number=payload.phone_number.strip(),
        message=route.sms_summary,
        category="directions",
    )


@app.post("/api/sms/trigger-reminder")
def trigger_lecture_reminder(payload: TriggerReminderRequest) -> dict[str, object]:
    lecture = db.get_lecture(payload.lecture_id)
    if lecture is None:
        raise HTTPException(status_code=404, detail="Lecture not found.")
    logs = sms_service.send_lecture_reminder_to_subscribers(
        lecture,
        custom_note=payload.custom_note,
        category="reminder",
    )
    return {"sent_count": len(logs), "logs": logs}


@app.post("/api/sms/inbound", response_model=SmsMessageLog)
def receive_inbound_sms(payload: InboundSmsRequest) -> SmsMessageLog:
    return sms_service.handle_inbound_sms(payload.phone_number.strip(), payload.message)


@app.get("/api/sms/logs", response_model=list[SmsMessageLog])
def get_sms_logs(limit: int = Query(default=80, le=200)) -> list[SmsMessageLog]:
    return db.list_sms_logs(limit=limit)


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
