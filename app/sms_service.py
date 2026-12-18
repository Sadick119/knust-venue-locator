from __future__ import annotations

import os
import re
from typing import Optional

import httpx

from app import db, routing
from app.models import LectureSession, SmsMessageLog


def get_sms_provider() -> str:
    return os.environ.get("SMS_PROVIDER", "simulator").strip().lower() or "simulator"


def dispatch_sms(
    *,
    phone_number: str,
    message: str,
    category: str = "notification",
) -> SmsMessageLog:
    """Send an SMS via configured provider (arkesel/hubtel/twilio) or built-in simulator."""
    provider = get_sms_provider()
    status = "delivered (simulator)"

    if provider == "arkesel":
        api_key = os.environ.get("ARKESEL_API_KEY", "").strip()
        sender = os.environ.get("SMS_SENDER_ID", "KNUST-NAV").strip()[:11]
        if not api_key:
            status = "failed: ARKESEL_API_KEY missing"
        else:
            try:
                resp = httpx.post(
                    "https://sms.arkesel.com/api/v2/sms/send",
                    headers={"api-key": api_key},
                    json={"sender": sender, "message": message, "recipients": [phone_number]},
                    timeout=10.0,
                )
                status = "sent (arkesel)" if resp.is_success else f"failed ({resp.status_code})"
            except Exception as exc:
                status = f"failed ({exc})"
    elif provider == "hubtel":
        cid = os.environ.get("HUBTEL_CLIENT_ID", "").strip()
        csec = os.environ.get("HUBTEL_CLIENT_SECRET", "").strip()
        sender = os.environ.get("SMS_SENDER_ID", "KNUST-NAV").strip()[:11]
        if not cid or not csec:
            status = "failed: HUBTEL credentials missing"
        else:
            try:
                resp = httpx.get(
                    "https://smsc.hubtel.com/v1/messages/send",
                    params={
                        "clientid": cid,
                        "clientsecret": csec,
                        "from": sender,
                        "to": phone_number,
                        "content": message,
                    },
                    timeout=10.0,
                )
                status = "sent (hubtel)" if resp.is_success else f"failed ({resp.status_code})"
            except Exception as exc:
                status = f"failed ({exc})"
    elif provider == "twilio":
        sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
        tok = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
        from_num = os.environ.get("TWILIO_FROM_NUMBER", "").strip()
        if not sid or not tok or not from_num:
            status = "failed: TWILIO credentials missing"
        else:
            try:
                resp = httpx.post(
                    f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                    auth=(sid, tok),
                    data={"From": from_num, "To": phone_number, "Body": message},
                    timeout=10.0,
                )
                status = "sent (twilio)" if resp.is_success else f"failed ({resp.status_code})"
            except Exception as exc:
                status = f"failed ({exc})"

    return db.log_sms(
        direction="outbound",
        phone_number=phone_number,
        message_body=message,
        provider=provider,
        status=status,
        category=category,
    )


def _format_lecture_reminder(
    lecture: LectureSession,
    origin_building_id: str,
    custom_note: str = "",
) -> str:
    venue = db.get_venue(lecture.venue_id)
    route = routing.compute_walking_route(
        from_building_id=origin_building_id,
        to_venue=venue,
    )
    prefix = "VENUE CHANGE ALERT! " if lecture.venue_changed else "CLASS REMINDER: "
    note = custom_note or lecture.change_note
    note_part = f" Note: {note}." if note else ""
    return (
        f"{prefix}{lecture.course_code} ({lecture.day_of_week} {lecture.start_time}-{lecture.end_time}) "
        f"is at {lecture.room_code}, {lecture.building_name} ({lecture.floor}). "
        f"Walk from {route.origin_name}: {route.total_distance_meters}m (~{route.estimated_walk_minutes} min). "
        f"Leave {route.total_leave_ahead_minutes} min early. Cue: {route.visual_cue}{note_part}"
    )


def send_lecture_reminder_to_subscribers(
    lecture: LectureSession,
    *,
    custom_note: str = "",
    category: str = "reminder",
) -> list[SmsMessageLog]:
    subs = [s for s in db.list_subscriptions() if s.active]
    logs: list[SmsMessageLog] = []
    for sub in subs:
        body = _format_lecture_reminder(
            lecture,
            origin_building_id=sub.origin_building_id,
            custom_note=custom_note,
        )
        logs.append(
            dispatch_sms(
                phone_number=sub.phone_number,
                message=body,
                category=category,
            )
        )
    return logs


def handle_inbound_sms(phone_number: str, raw_message: str) -> SmsMessageLog:
    """Parse feature-phone SMS commands (LOC, DIR, NEXT, HELP) and dispatch reply."""
    text = re.sub(r"\s+", " ", (raw_message or "").strip())
    db.log_sms(
        direction="inbound",
        phone_number=phone_number,
        message_body=text,
        provider=get_sms_provider(),
        status="received",
        category="inbound_query",
    )

    upper = text.upper()
    reply = ""

    if not upper or upper == "HELP":
        reply = (
            "KNUST Venue Locator SMS Commands:\n"
            "1) LOC <ROOM or COURSE> (e.g. LOC CE 204 or LOC TE 151)\n"
            "2) DIR <FROM> TO <VENUE> (e.g. DIR CONTI TO BK FF1)\n"
            "3) NEXT (shows next Telecom Yr 1 class & directions)"
        )
    elif upper.startswith("DIR "):
        match = re.match(r"^DIR\s+(.+?)\s+TO\s+(.+)$", text, re.IGNORECASE)
        if not match:
            reply = "Format: DIR <START HALL/LANDMARK> TO <ROOM/BUILDING>. Example: DIR CONTI TO CE 204"
        else:
            from_q, to_q = match.group(1).strip(), match.group(2).strip()
            origin_b = db.find_building_by_query(from_q)
            dest_v = db.find_venue_by_query(to_q)
            dest_b = None if dest_v else db.find_building_by_query(to_q)
            if not dest_v and not dest_b:
                reply = f"Venue '{to_q}' not found. Try CE 204, BK FF1, KUMAPLEY, PB 101, or TELECOM LAB."
            else:
                route = routing.compute_walking_route(
                    from_building_id=origin_b.id if origin_b else "engineering-gate",
                    to_venue=dest_v,
                    to_building=dest_b,
                )
                reply = route.sms_summary
    elif upper.startswith("LOC "):
        query = text[4:].strip()
        # Check course code first
        lectures = db.list_lectures(search=query)
        exact_lec = next(
            (l for l in lectures if l.course_code.upper() == query.upper()),
            lectures[0] if lectures else None,
        )
        venue = db.find_venue_by_query(query)
        building = None if venue else db.find_building_by_query(query)

        if venue is not None:
            b = db.get_building(venue.building_id)
            assert b is not None
            reply = (
                f"{venue.room_code} ({venue.room_name}) is in {b.name}, {venue.floor}. "
                f"GPS: {b.latitude:.5f}, {b.longitude:.5f}. "
                f"Cue: {b.visual_cue} Inside: {venue.directions_inside}"
            )
        elif exact_lec is not None:
            b = db.get_building(exact_lec.building_id)
            cue = b.visual_cue if b else ""
            reply = (
                f"{exact_lec.course_code} ({exact_lec.day_of_week} {exact_lec.start_time}) is at "
                f"{exact_lec.room_code}, {exact_lec.building_name} ({exact_lec.floor}). Cue: {cue}"
            )
        elif building is not None:
            reply = (
                f"{building.name} ({building.short_code}) on {building.landmark_road}. "
                f"GPS: {building.latitude:.5f}, {building.longitude:.5f}. "
                f"Cue: {building.visual_cue}"
            )
        else:
            reply = f"No venue or course matched '{query}'. Reply HELP for examples."
    elif upper.startswith("NEXT"):
        lectures = db.list_lectures()
        if not lectures:
            reply = "No lectures found in timetable yet."
        else:
            nxt = lectures[0]
            subs = [s for s in db.list_subscriptions() if s.phone_number == phone_number]
            origin_id = subs[0].origin_building_id if subs else "unity-hall"
            reply = _format_lecture_reminder(nxt, origin_building_id=origin_id)
    else:
        # Treat plain text as a quick LOC search
        venue = db.find_venue_by_query(text)
        if venue is not None:
            b = db.get_building(venue.building_id)
            assert b is not None
            reply = (
                f"{venue.room_code} is in {b.name} ({venue.floor}). "
                f"Cue: {b.visual_cue} Inside: {venue.directions_inside}"
            )
        else:
            reply = (
                "Unknown command. Send: LOC <ROOM/COURSE>, DIR <FROM> TO <ROOM>, or NEXT. "
                "Send HELP for examples."
            )

    return dispatch_sms(
        phone_number=phone_number,
        message=reply,
        category="inbound_reply",
    )
