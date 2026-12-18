from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class Building(BaseModel):
    id: str
    name: str
    short_code: str
    category: Literal[
        "engineering",
        "auditorium",
        "hall",
        "library",
        "shuttle_hub",
        "academic",
    ]
    latitude: float
    longitude: float
    description: str
    visual_cue: str
    landmark_road: str = ""
    image_url: Optional[str] = None
    floors: str = ""


class VenueRoom(BaseModel):
    id: int
    room_code: str
    room_name: str
    building_id: str
    building_name: str
    floor: str
    capacity: int = 80
    room_type: str = "Lecture Room"
    directions_inside: str = ""
    latitude: float
    longitude: float
    image_url: Optional[str] = None


class LectureSession(BaseModel):
    id: int
    course_code: str
    course_title: str
    program: str = "BSc. Telecommunication Engineering"
    year_level: int = 1
    day_of_week: str
    start_time: str
    end_time: str
    lecturer: str = ""
    venue_id: int
    room_code: str
    room_name: str
    building_id: str
    building_name: str
    floor: str
    image_url: Optional[str] = None
    venue_changed: bool = False
    change_note: str = ""


class LectureCreate(BaseModel):
    course_code: str
    course_title: str
    program: str = "BSc. Telecommunication Engineering"
    year_level: int = 1
    day_of_week: str
    start_time: str
    end_time: str
    lecturer: str = ""
    venue_id: int


class LectureVenueChangeRequest(BaseModel):
    new_venue_id: int
    change_note: str = ""
    notify_sms: bool = True


class RouteStep(BaseModel):
    instruction: str
    distance_meters: int
    duration_minutes: float
    landmark: str = ""
    latitude: float
    longitude: float


class RouteResponse(BaseModel):
    origin_name: str
    destination_name: str
    destination_room_code: Optional[str] = None
    destination_floor: Optional[str] = None
    directions_inside: Optional[str] = None
    visual_cue: str = ""
    image_url: Optional[str] = None
    total_distance_meters: int
    estimated_walk_minutes: int
    recommended_buffer_minutes: int = 10
    total_leave_ahead_minutes: int
    polyline: list[list[float]] = Field(default_factory=list)
    steps: list[RouteStep] = Field(default_factory=list)
    sms_summary: str


class StudentSubscription(BaseModel):
    id: int
    student_name: str
    index_number: str
    phone_number: str
    program: str
    year_level: int
    origin_building_id: str
    lead_minutes: int
    active: bool = True
    created_at: str


class StudentSubscriptionCreate(BaseModel):
    student_name: str
    index_number: str
    phone_number: str
    program: str = "BSc. Telecommunication Engineering"
    year_level: int = 1
    origin_building_id: str = "unity-hall"
    lead_minutes: int = 30


class SmsMessageLog(BaseModel):
    id: int
    direction: Literal["outbound", "inbound"]
    phone_number: str
    message_body: str
    provider: str
    status: str
    category: str
    created_at: str


class InboundSmsRequest(BaseModel):
    phone_number: str = "+233240000001"
    message: str


class SendDirectionsSmsRequest(BaseModel):
    phone_number: str
    from_id: Optional[str] = None
    from_lat: Optional[float] = None
    from_lng: Optional[float] = None
    to_venue_id: Optional[int] = None
    to_building_id: Optional[str] = None


class TriggerReminderRequest(BaseModel):
    lecture_id: int
    custom_note: str = ""
