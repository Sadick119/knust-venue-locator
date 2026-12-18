from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from app.models import (
    Building,
    LectureCreate,
    LectureSession,
    SmsMessageLog,
    StudentSubscription,
    StudentSubscriptionCreate,
    VenueRoom,
)

BASE_DIR = Path(__file__).resolve().parent.parent


def get_db_path() -> Path:
    data_dir = Path(os.environ.get("KNUST_DATA_DIR", BASE_DIR / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "knust_venues.db"


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


SEED_BUILDINGS: list[dict[str, object]] = [
    {
        "id": "caesar-building",
        "name": "Caesar Building (Telecom & Electrical Engineering)",
        "short_code": "CAESAR",
        "category": "engineering",
        "latitude": 6.67262,
        "longitude": -1.56614,
        "description": (
            "Houses the Department of Telecommunication Engineering, Electrical/Electronic Engineering, "
            "and Computer Engineering lecture rooms, staff offices, and labs."
        ),
        "visual_cue": (
            "3-storey cream & yellow building with a red/orange sign over the ground-floor entrance "
            "and green recycling bins beside the front car park."
        ),
        "landmark_road": "College of Engineering Enclave / Wuddah-Martey Close",
        "image_url": "/static/buildings/caesar_building.jpg",
        "floors": "Ground, 1st, 2nd & 3rd Floors",
    },
    {
        "id": "bamfo-kwakye",
        "name": "Bamfo-Kwakye Building (Aeroplane Block)",
        "short_code": "BK",
        "category": "engineering",
        "latitude": 6.67331,
        "longitude": -1.56553,
        "description": (
            "Central College of Engineering teaching block containing lecture rooms (GF/FF/SF), "
            "College Library, and the KNUST-CoE Innovation Centre."
        ),
        "visual_cue": (
            "Unmistakable 4-storey yellow-trimmed block facing the green lawn with a mounted white/red "
            "aeroplane and satellite dish on Wuddah-Martey Close."
        ),
        "landmark_road": "Wuddah-Martey Close",
        "image_url": "/static/buildings/bamfo_kwakye.jpg",
        "floors": "Ground (GF), First (FF), Second (SF) & Third (TF) Floors",
    },
    {
        "id": "kumapley-auditorium",
        "name": "Kumapley Auditorium (CoE Auditorium)",
        "short_code": "KUMAPLEY",
        "category": "auditorium",
        "latitude": 6.67308,
        "longitude": -1.56491,
        "description": (
            "Main large-capacity College of Engineering auditorium used for joint first-year engineering "
            "lectures, orientations, and large seminars."
        ),
        "visual_cue": (
            "Wide cream-and-gold gabled hall with protruding rectangular acoustic wall panels, a green "
            "'KUMAPLEY AUDITORIUM' sign, and brick-paved forecourt."
        ),
        "landmark_road": "College of Engineering Central Court",
        "image_url": "/static/buildings/kumapley_auditorium.jpg",
        "floors": "Main Auditorium Level & Balcony",
    },
    {
        "id": "petroleum-building",
        "name": "Petroleum & Engineering Lecture Block",
        "short_code": "PETRO",
        "category": "engineering",
        "latitude": 6.67335,
        "longitude": -1.56427,
        "description": (
            "Multi-storey Engineering lecture and laboratory block east of Kumapley Auditorium, "
            "hosting shared Year 1 engineering classes and labs."
        ),
        "visual_cue": (
            "4-storey cream-and-mustard-yellow building featuring a distinct green-roofed gable entrance "
            "porch and shaded carports on the right."
        ),
        "landmark_road": "College of Engineering East Court",
        "image_url": "/static/buildings/petroleum_building.jpg",
        "floors": "Ground, 1st, 2nd & 3rd Floors",
    },
    {
        "id": "new-engineering-annex",
        "name": "New Engineering & Telecom Labs Annex",
        "short_code": "NEB",
        "category": "engineering",
        "latitude": 6.67375,
        "longitude": -1.56505,
        "description": (
            "Modern 3-storey engineering annex housing Telecommunication & Electronics labs, "
            "seminar rooms, and tutorial spaces."
        ),
        "visual_cue": (
            "3-storey yellow-accented building with open white-railed verandas on the front face, "
            "full-height glass stairwells, and green arched parking canopies in front."
        ),
        "landmark_road": "North Engineering Courtyard",
        "image_url": "/static/buildings/new_engineering_annex.jpg",
        "floors": "Ground, 1st & 2nd Floors",
    },
    {
        "id": "engineering-gate",
        "name": "College of Engineering Shuttle Stop & Gate",
        "short_code": "COE-STOP",
        "category": "shuttle_hub",
        "latitude": 6.67420,
        "longitude": -1.56680,
        "description": "Main campus shuttle drop-off point for all College of Engineering buildings.",
        "visual_cue": "Main roundabout/turn-in at the College of Engineering entrance off the ring road.",
        "landmark_road": "Engineering Link Road",
        "image_url": None,
        "floors": "Ground Level",
    },
    {
        "id": "casely-hayford",
        "name": "Casely-Hayford Building (UITS / IDL)",
        "short_code": "CASELY",
        "category": "academic",
        "latitude": 6.67563,
        "longitude": -1.56799,
        "description": "Major academic, computer lab, and UITS/IDL hub between Engineering and Central Campus.",
        "visual_cue": "Large academic complex northwest of the College of Engineering.",
        "landmark_road": "Central Academic Spine",
        "image_url": None,
        "floors": "Ground to 3rd Floor",
    },
    {
        "id": "great-hall",
        "name": "KNUST Great Hall",
        "short_code": "GREAT-HALL",
        "category": "auditorium",
        "latitude": 6.67462,
        "longitude": -1.57327,
        "description": "Central landmark auditorium for university-wide orientations and general courses.",
        "visual_cue": "Iconic white modernist hall beside the Main Library.",
        "landmark_road": "University Drive",
        "image_url": None,
        "floors": "Main Hall",
    },
    {
        "id": "main-library",
        "name": "Prempeh II Library (Main Library)",
        "short_code": "LIB",
        "category": "library",
        "latitude": 6.67514,
        "longitude": -1.57300,
        "description": "KNUST Main Library and central academic rendezvous point.",
        "visual_cue": "Tall multi-storey library adjacent to the Great Hall.",
        "landmark_road": "Library Road",
        "image_url": None,
        "floors": "5 Floors",
    },
    {
        "id": "unity-hall",
        "name": "Unity Hall (Conti)",
        "short_code": "CONTI",
        "category": "hall",
        "latitude": 6.67953,
        "longitude": -1.57186,
        "description": "Twin-tower traditional hall of residence (popularly called Conti).",
        "visual_cue": "Distinctive twin high-rise residential towers north of the academic core.",
        "landmark_road": "Unity Hall Avenue",
        "image_url": None,
        "floors": "Residential Towers",
    },
    {
        "id": "university-hall",
        "name": "University Hall (Katanga)",
        "short_code": "KATANGA",
        "category": "hall",
        "latitude": 6.67265,
        "longitude": -1.57247,
        "description": "Traditional hall of residence (Katanga) west of the Great Hall.",
        "visual_cue": "Red-and-white traditional hall complex south of Queens Hall.",
        "landmark_road": "Katanga Road",
        "image_url": None,
        "floors": "Residential Blocks",
    },
    {
        "id": "independence-hall",
        "name": "Independence Hall (Indece)",
        "short_code": "INDECE",
        "category": "hall",
        "latitude": 6.67715,
        "longitude": -1.57175,
        "description": "Traditional hall of residence along the main academic-to-hall corridor.",
        "visual_cue": "Classic quadrangle hall near Unity and Republic Halls.",
        "landmark_road": "Hall Road",
        "image_url": None,
        "floors": "Residential Quadrangle",
    },
    {
        "id": "queens-hall",
        "name": "Queen Elizabeth II Hall (Queens)",
        "short_code": "QUEENS",
        "category": "hall",
        "latitude": 6.67707,
        "longitude": -1.57471,
        "description": "Traditional hall of residence near Republic Hall and Commercial Area.",
        "visual_cue": "Hall complex west of Independence Hall.",
        "landmark_road": "Queens Hall Road",
        "image_url": None,
        "floors": "Residential Blocks",
    },
    {
        "id": "republic-hall",
        "name": "Republic Hall (Repub)",
        "short_code": "REPUB",
        "category": "hall",
        "latitude": 6.67793,
        "longitude": -1.57379,
        "description": "Traditional hall of residence between Unity Hall and Queens Hall.",
        "visual_cue": "Multi-wing hall across from Independence Hall.",
        "landmark_road": "Republic Hall Road",
        "image_url": None,
        "floors": "Residential Wings",
    },
    {
        "id": "commercial-area",
        "name": "KNUST Commercial Area (Shuttle Terminal)",
        "short_code": "COMM",
        "category": "shuttle_hub",
        "latitude": 6.68315,
        "longitude": -1.57583,
        "description": "Main KNUST shuttle terminal, bookshop, banks, and student commercial hub.",
        "visual_cue": "Busy central shuttle terminal & Post Office hub on the northern end of campus.",
        "landmark_road": "Commercial Area Ring Road",
        "image_url": None,
        "floors": "Ground Level",
    },
]

# Connected pedestrian walkway graph (bidirectional edges between campus buildings)
WALKWAY_EDGES: list[tuple[str, str, str]] = [
    ("commercial-area", "republic-hall", "Walk south along the shuttle corridor past the Post Office toward Republic Hall."),
    ("commercial-area", "unity-hall", "Take the main footpath southeast toward Unity Hall (Conti) roundabout."),
    ("republic-hall", "queens-hall", "Head southwest across Hall Road to Queen Elizabeth II Hall."),
    ("republic-hall", "unity-hall", "Cross east past the hall junction to Unity Hall."),
    ("republic-hall", "independence-hall", "Walk southeast toward Independence Hall."),
    ("queens-hall", "university-hall", "Continue south past the Queens junction toward University Hall (Katanga)."),
    ("queens-hall", "main-library", "Walk southeast past the roundabout to Prempeh II Library."),
    ("unity-hall", "independence-hall", "Walk south from Conti toward Independence Hall."),
    ("independence-hall", "main-library", "Continue south along Library Road to Prempeh II Library."),
    ("independence-hall", "casely-hayford", "Take the eastern footpath past the academic lawns toward Casely-Hayford Building."),
    ("university-hall", "great-hall", "Walk east past the parade ground to the KNUST Great Hall."),
    ("main-library", "great-hall", "Walk 60m south across the plaza between the Main Library and Great Hall."),
    ("main-library", "casely-hayford", "Walk east along the Central Academic Spine toward Casely-Hayford Building."),
    ("great-hall", "casely-hayford", "Head east-northeast past the science lawns toward Casely-Hayford Building."),
    ("casely-hayford", "engineering-gate", "Continue southeast along Engineering Link Road to the College of Engineering Shuttle Stop."),
    ("engineering-gate", "bamfo-kwakye", "Enter the College of Engineering and walk straight toward the green lawn with the mounted aeroplane (Bamfo-Kwakye Building)."),
    ("engineering-gate", "caesar-building", "Turn right at the Engineering entrance toward the parking lot; look for the 3-storey cream/yellow Caesar Building with the red entrance sign."),
    ("engineering-gate", "new-engineering-annex", "Keep slightly left past the green carports to reach the New Engineering & Telecom Labs Annex."),
    ("bamfo-kwakye", "caesar-building", "Walk southwest past the satellite dish and parking area to reach the Caesar Building."),
    ("bamfo-kwakye", "kumapley-auditorium", "Walk east across Wuddah-Martey Close and the paved forecourt to Kumapley Auditorium."),
    ("bamfo-kwakye", "new-engineering-annex", "Walk north across the courtyard behind the palm trees to the New Engineering & Telecom Labs Annex."),
    ("kumapley-auditorium", "petroleum-building", "Walk east past Kumapley Auditorium's brick forecourt to the 4-storey Petroleum Building with the green gable entrance."),
    ("kumapley-auditorium", "new-engineering-annex", "Head north past the paved forecourt toward the green carports at the New Engineering Annex."),
    ("new-engineering-annex", "petroleum-building", "Walk southeast from the green carports to the Petroleum & Engineering Lecture Block."),
]

SEED_ROOMS: list[dict[str, object]] = [
    {
        "room_code": "CE 101",
        "room_name": "Telecom & Electrical Lecture Room 101",
        "building_id": "caesar-building",
        "floor": "Ground Floor",
        "capacity": 90,
        "room_type": "Lecture Room",
        "directions_inside": "Enter through the red-sign main doors; first lecture hall on the right corridor.",
    },
    {
        "room_code": "CE 204",
        "room_name": "Telecom Engineering Room 204",
        "building_id": "caesar-building",
        "floor": "1st Floor",
        "capacity": 70,
        "room_type": "Lecture Room",
        "directions_inside": "Enter via the red-sign entrance, climb one flight of stairs on the left, 2nd door along the balcony.",
    },
    {
        "room_code": "CE 313",
        "room_name": "Telecom Systems & Signal Lab",
        "building_id": "caesar-building",
        "floor": "2nd Floor",
        "capacity": 60,
        "room_type": "Laboratory",
        "directions_inside": "Climb to the 2nd floor of Caesar Building; room 313 is midway down the main corridor.",
    },
    {
        "room_code": "TELECOM LAB",
        "room_name": "Microwave, Optical & Modern Comms Lab",
        "building_id": "new-engineering-annex",
        "floor": "1st Floor",
        "capacity": 50,
        "room_type": "Laboratory",
        "directions_inside": "Enter past the green-roofed carports, take the glass stairwell up 1 floor to the Telecommunications Lab wing.",
    },
    {
        "room_code": "NEB 101",
        "room_name": "New Engineering Lecture Room 101",
        "building_id": "new-engineering-annex",
        "floor": "Ground Floor",
        "capacity": 100,
        "room_type": "Lecture Room",
        "directions_inside": "Walk straight under the white-railed veranda entrance; room is immediately on the ground floor.",
    },
    {
        "room_code": "BK GF1",
        "room_name": "Bamfo-Kwakye Ground Floor Room 1",
        "building_id": "bamfo-kwakye",
        "floor": "Ground Floor",
        "capacity": 120,
        "room_type": "Lecture Room",
        "directions_inside": "Face the Aeroplane Block from the lawn; enter the left wing ground-floor corridor.",
    },
    {
        "room_code": "BK FF1",
        "room_name": "Bamfo-Kwakye First Floor Room 1",
        "building_id": "bamfo-kwakye",
        "floor": "1st Floor",
        "capacity": 120,
        "room_type": "Lecture Room",
        "directions_inside": "Take the external staircase on the left end of the Aeroplane Block up 1 floor; walk along the walkway to FF1.",
    },
    {
        "room_code": "BK SF2",
        "room_name": "Bamfo-Kwakye Second Floor Room 2",
        "building_id": "bamfo-kwakye",
        "floor": "2nd Floor",
        "capacity": 100,
        "room_type": "Lecture Room",
        "directions_inside": "Climb the left exterior stairs two levels up; SF2 is the second lecture room along the open corridor.",
    },
    {
        "room_code": "KA MAIN",
        "room_name": "Kumapley Auditorium Main Hall",
        "building_id": "kumapley-auditorium",
        "floor": "Main Level",
        "capacity": 450,
        "room_type": "Auditorium",
        "directions_inside": "Walk across the brick-paved courtyard and enter through the wide double doors beneath the green 'Kumapley Auditorium' sign.",
    },
    {
        "room_code": "PB 101",
        "room_name": "Petroleum Block Lecture Room 101",
        "building_id": "petroleum-building",
        "floor": "Ground Floor",
        "capacity": 110,
        "room_type": "Lecture Room",
        "directions_inside": "Enter through the green-roofed gable porch; PB 101 is on the ground floor to your left.",
    },
    {
        "room_code": "PB 202",
        "room_name": "Petroleum Block Lecture Room 202",
        "building_id": "petroleum-building",
        "floor": "1st Floor",
        "capacity": 95,
        "room_type": "Lecture Room",
        "directions_inside": "Enter the green gable porch, take the central stairs to the 1st floor, turn right to PB 202.",
    },
]

SEED_LECTURES: list[dict[str, object]] = [
    {
        "course_code": "TE 151",
        "course_title": "Applied Electricity & Circuit Fundamentals",
        "day_of_week": "Monday",
        "start_time": "08:00",
        "end_time": "10:00",
        "lecturer": "Dr. K. Boateng",
        "room_code": "KA MAIN",
    },
    {
        "course_code": "MATH 151",
        "course_title": "Algebra & Calculus for Engineers",
        "day_of_week": "Monday",
        "start_time": "10:30",
        "end_time": "12:30",
        "lecturer": "Prof. A. Mensah",
        "room_code": "BK FF1",
    },
    {
        "course_code": "TE 153",
        "course_title": "Engineering Drawing & CAD",
        "day_of_week": "Tuesday",
        "start_time": "08:00",
        "end_time": "10:00",
        "lecturer": "Ing. S. Owusu",
        "room_code": "CE 204",
    },
    {
        "course_code": "CSM 157",
        "course_title": "Introduction to Structured Programming",
        "day_of_week": "Wednesday",
        "start_time": "09:00",
        "end_time": "11:00",
        "lecturer": "Dr. E. Appiah",
        "room_code": "PB 101",
    },
    {
        "course_code": "TE 161",
        "course_title": "Introduction to Telecommunication Systems Lab",
        "day_of_week": "Thursday",
        "start_time": "13:00",
        "end_time": "15:00",
        "lecturer": "Ing. M. Adjei",
        "room_code": "TELECOM LAB",
    },
    {
        "course_code": "ENGL 157",
        "course_title": "Communication Skills I",
        "day_of_week": "Friday",
        "start_time": "08:00",
        "end_time": "10:00",
        "lecturer": "Dr. F. Osei",
        "room_code": "BK GF1",
    },
]


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS buildings (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                short_code TEXT NOT NULL,
                category TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                description TEXT NOT NULL,
                visual_cue TEXT NOT NULL,
                landmark_road TEXT NOT NULL DEFAULT '',
                image_url TEXT,
                floors TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS venues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_code TEXT NOT NULL UNIQUE,
                room_name TEXT NOT NULL,
                building_id TEXT NOT NULL,
                floor TEXT NOT NULL,
                capacity INTEGER NOT NULL DEFAULT 80,
                room_type TEXT NOT NULL DEFAULT 'Lecture Room',
                directions_inside TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (building_id) REFERENCES buildings(id)
            );

            CREATE TABLE IF NOT EXISTS lectures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_code TEXT NOT NULL,
                course_title TEXT NOT NULL,
                program TEXT NOT NULL DEFAULT 'BSc. Telecommunication Engineering',
                year_level INTEGER NOT NULL DEFAULT 1,
                day_of_week TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                lecturer TEXT NOT NULL DEFAULT '',
                venue_id INTEGER NOT NULL,
                venue_changed INTEGER NOT NULL DEFAULT 0,
                change_note TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (venue_id) REFERENCES venues(id)
            );

            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                index_number TEXT NOT NULL,
                phone_number TEXT NOT NULL UNIQUE,
                program TEXT NOT NULL DEFAULT 'BSc. Telecommunication Engineering',
                year_level INTEGER NOT NULL DEFAULT 1,
                origin_building_id TEXT NOT NULL DEFAULT 'unity-hall',
                lead_minutes INTEGER NOT NULL DEFAULT 30,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sms_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                direction TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                message_body TEXT NOT NULL,
                provider TEXT NOT NULL,
                status TEXT NOT NULL,
                category TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        # Seed buildings if empty
        b_count = conn.execute("SELECT COUNT(*) FROM buildings").fetchone()[0]
        if b_count == 0:
            for b in SEED_BUILDINGS:
                conn.execute(
                    """
                    INSERT INTO buildings (
                        id, name, short_code, category, latitude, longitude,
                        description, visual_cue, landmark_road, image_url, floors
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        b["id"],
                        b["name"],
                        b["short_code"],
                        b["category"],
                        b["latitude"],
                        b["longitude"],
                        b["description"],
                        b["visual_cue"],
                        b["landmark_road"],
                        b["image_url"],
                        b["floors"],
                    ),
                )

        v_count = conn.execute("SELECT COUNT(*) FROM venues").fetchone()[0]
        if v_count == 0:
            for v in SEED_ROOMS:
                conn.execute(
                    """
                    INSERT INTO venues (
                        room_code, room_name, building_id, floor, capacity, room_type, directions_inside
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        v["room_code"],
                        v["room_name"],
                        v["building_id"],
                        v["floor"],
                        v["capacity"],
                        v["room_type"],
                        v["directions_inside"],
                    ),
                )

        l_count = conn.execute("SELECT COUNT(*) FROM lectures").fetchone()[0]
        if l_count == 0:
            for lec in SEED_LECTURES:
                v_row = conn.execute(
                    "SELECT id FROM venues WHERE room_code = ?", (lec["room_code"],)
                ).fetchone()
                if v_row is not None:
                    conn.execute(
                        """
                        INSERT INTO lectures (
                            course_code, course_title, day_of_week, start_time, end_time, lecturer, venue_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            lec["course_code"],
                            lec["course_title"],
                            lec["day_of_week"],
                            lec["start_time"],
                            lec["end_time"],
                            lec["lecturer"],
                            v_row["id"],
                        ),
                    )

        s_count = conn.execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0]
        if s_count == 0:
            conn.execute(
                """
                INSERT INTO subscriptions (
                    student_name, index_number, phone_number, program, year_level,
                    origin_building_id, lead_minutes, active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    "Kwame Boateng",
                    "20914567",
                    "+233240000001",
                    "BSc. Telecommunication Engineering",
                    1,
                    "unity-hall",
                    30,
                    _now_iso(),
                ),
            )


def list_buildings() -> list[Building]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM buildings ORDER BY category, name").fetchall()
        return [Building(**dict(r)) for r in rows]


def get_building(building_id: str) -> Optional[Building]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM buildings WHERE id = ?", (building_id,)).fetchone()
        return Building(**dict(row)) if row else None


def list_venues(search: Optional[str] = None, building_id: Optional[str] = None) -> list[VenueRoom]:
    clauses: list[str] = []
    params: list[object] = []
    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append(
            "(v.room_code LIKE ? OR v.room_name LIKE ? OR b.name LIKE ? OR b.short_code LIKE ?)"
        )
        params.extend([like, like, like, like])
    if building_id:
        clauses.append("v.building_id = ?")
        params.append(building_id)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT v.*, b.name AS building_name, b.latitude, b.longitude, b.image_url
            FROM venues v
            JOIN buildings b ON v.building_id = b.id
            {where_sql}
            ORDER BY b.name, v.room_code
            """,
            params,
        ).fetchall()
        return [VenueRoom(**dict(r)) for r in rows]


def get_venue(venue_id: int) -> Optional[VenueRoom]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT v.*, b.name AS building_name, b.latitude, b.longitude, b.image_url
            FROM venues v
            JOIN buildings b ON v.building_id = b.id
            WHERE v.id = ?
            """,
            (venue_id,),
        ).fetchone()
        return VenueRoom(**dict(row)) if row else None


def find_venue_by_query(query: str) -> Optional[VenueRoom]:
    cleaned = query.strip()
    if not cleaned:
        return None
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT v.*, b.name AS building_name, b.latitude, b.longitude, b.image_url
            FROM venues v
            JOIN buildings b ON v.building_id = b.id
            WHERE UPPER(v.room_code) = UPPER(?)
               OR UPPER(v.room_code) LIKE UPPER(?)
               OR UPPER(v.room_name) LIKE UPPER(?)
               OR UPPER(b.short_code) = UPPER(?)
               OR UPPER(b.name) LIKE UPPER(?)
            ORDER BY CASE WHEN UPPER(v.room_code) = UPPER(?) THEN 0 ELSE 1 END, v.id
            LIMIT 1
            """,
            (cleaned, f"%{cleaned}%", f"%{cleaned}%", cleaned, f"%{cleaned}%", cleaned),
        ).fetchone()
        return VenueRoom(**dict(row)) if row else None


def find_building_by_query(query: str) -> Optional[Building]:
    cleaned = query.strip()
    if not cleaned:
        return None
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT * FROM buildings
            WHERE LOWER(id) = LOWER(?)
               OR UPPER(short_code) = UPPER(?)
               OR LOWER(name) LIKE LOWER(?)
            ORDER BY CASE WHEN LOWER(id) = LOWER(?) OR UPPER(short_code) = UPPER(?) THEN 0 ELSE 1 END
            LIMIT 1
            """,
            (cleaned, cleaned, f"%{cleaned}%", cleaned, cleaned),
        ).fetchone()
        return Building(**dict(row)) if row else None


def list_lectures(day: Optional[str] = None, search: Optional[str] = None) -> list[LectureSession]:
    clauses: list[str] = []
    params: list[object] = []
    if day and day.strip():
        clauses.append("LOWER(l.day_of_week) = LOWER(?)")
        params.append(day.strip())
    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append(
            "(l.course_code LIKE ? OR l.course_title LIKE ? OR v.room_code LIKE ? OR b.name LIKE ?)"
        )
        params.extend([like, like, like, like])
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT l.*, v.room_code, v.room_name, v.building_id, v.floor,
                   b.name AS building_name, b.image_url
            FROM lectures l
            JOIN venues v ON l.venue_id = v.id
            JOIN buildings b ON v.building_id = b.id
            {where_sql}
            ORDER BY CASE l.day_of_week
                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                ELSE 6 END, l.start_time
            """,
            params,
        ).fetchall()
        return [
            LectureSession(**{**dict(r), "venue_changed": bool(r["venue_changed"])})
            for r in rows
        ]


def get_lecture(lecture_id: int) -> Optional[LectureSession]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT l.*, v.room_code, v.room_name, v.building_id, v.floor,
                   b.name AS building_name, b.image_url
            FROM lectures l
            JOIN venues v ON l.venue_id = v.id
            JOIN buildings b ON v.building_id = b.id
            WHERE l.id = ?
            """,
            (lecture_id,),
        ).fetchone()
        if not row:
            return None
        return LectureSession(**{**dict(row), "venue_changed": bool(row["venue_changed"])})


def create_lecture(payload: LectureCreate) -> LectureSession:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO lectures (
                course_code, course_title, program, year_level,
                day_of_week, start_time, end_time, lecturer, venue_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.course_code.strip().upper(),
                payload.course_title.strip(),
                payload.program.strip(),
                payload.year_level,
                payload.day_of_week.strip(),
                payload.start_time.strip(),
                payload.end_time.strip(),
                payload.lecturer.strip(),
                payload.venue_id,
            ),
        )
        new_id = cur.lastrowid
    lec = get_lecture(int(new_id))
    assert lec is not None
    return lec


def update_lecture_venue(
    lecture_id: int, new_venue_id: int, change_note: str
) -> Optional[LectureSession]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE lectures
            SET venue_id = ?, venue_changed = 1, change_note = ?
            WHERE id = ?
            """,
            (new_venue_id, change_note.strip(), lecture_id),
        )
        if cur.rowcount == 0:
            return None
    return get_lecture(lecture_id)


def list_subscriptions() -> list[StudentSubscription]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM subscriptions ORDER BY id DESC").fetchall()
        return [StudentSubscription(**{**dict(r), "active": bool(r["active"])}) for r in rows]


def upsert_subscription(payload: StudentSubscriptionCreate) -> StudentSubscription:
    now = _now_iso()
    phone = payload.phone_number.strip()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO subscriptions (
                student_name, index_number, phone_number, program, year_level,
                origin_building_id, lead_minutes, active, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(phone_number) DO UPDATE SET
                student_name = excluded.student_name,
                index_number = excluded.index_number,
                program = excluded.program,
                year_level = excluded.year_level,
                origin_building_id = excluded.origin_building_id,
                lead_minutes = excluded.lead_minutes,
                active = 1
            """,
            (
                payload.student_name.strip(),
                payload.index_number.strip(),
                phone,
                payload.program.strip(),
                payload.year_level,
                payload.origin_building_id,
                payload.lead_minutes,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM subscriptions WHERE phone_number = ?", (phone,)
        ).fetchone()
        assert row is not None
        return StudentSubscription(**{**dict(row), "active": bool(row["active"])})


def log_sms(
    *,
    direction: str,
    phone_number: str,
    message_body: str,
    provider: str,
    status: str,
    category: str,
) -> SmsMessageLog:
    now = _now_iso()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO sms_logs (
                direction, phone_number, message_body, provider, status, category, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (direction, phone_number, message_body, provider, status, category, now),
        )
        row = conn.execute("SELECT * FROM sms_logs WHERE id = ?", (cur.lastrowid,)).fetchone()
        assert row is not None
        return SmsMessageLog(**dict(row))


def list_sms_logs(limit: int = 80) -> list[SmsMessageLog]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM sms_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [SmsMessageLog(**dict(r)) for r in rows]
