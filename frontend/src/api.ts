import type {
  Building,
  HealthStatus,
  LectureSession,
  RouteResponse,
  SmsMessageLog,
  StudentSubscription,
  VenueRoom,
} from "./types";

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    let msg = `Request failed (${res.status})`;
    try {
      const parsed = JSON.parse(text);
      if (parsed?.detail) msg = String(parsed.detail);
    } catch {
      if (text) msg = text;
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthStatus> {
  return handleJson(await fetch("/api/health"));
}

export async function fetchBuildings(): Promise<Building[]> {
  return handleJson(await fetch("/api/buildings"));
}

export async function fetchVenues(search?: string): Promise<VenueRoom[]> {
  const qs = search ? `?search=${encodeURIComponent(search)}` : "";
  return handleJson(await fetch(`/api/venues${qs}`));
}

export async function fetchRoute(params: {
  fromId?: string;
  fromLat?: number;
  fromLng?: number;
  toVenueId?: number;
  toBuildingId?: string;
}): Promise<RouteResponse> {
  const qs = new URLSearchParams();
  if (params.fromId) qs.set("from_id", params.fromId);
  if (params.fromLat !== undefined) qs.set("from_lat", String(params.fromLat));
  if (params.fromLng !== undefined) qs.set("from_lng", String(params.fromLng));
  if (params.toVenueId !== undefined) qs.set("to_venue_id", String(params.toVenueId));
  if (params.toBuildingId) qs.set("to_building_id", params.toBuildingId);
  return handleJson(await fetch(`/api/route?${qs.toString()}`));
}

export async function fetchLectures(day?: string): Promise<LectureSession[]> {
  const qs = day ? `?day=${encodeURIComponent(day)}` : "";
  return handleJson(await fetch(`/api/lectures${qs}`));
}

export async function createLecture(payload: {
  course_code: string;
  course_title: string;
  day_of_week: string;
  start_time: string;
  end_time: string;
  lecturer: string;
  venue_id: number;
}): Promise<LectureSession> {
  return handleJson(
    await fetch("/api/lectures", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function changeLectureVenue(
  lectureId: number,
  newVenueId: number,
  changeNote: string,
  notifySms = true
): Promise<{ lecture: LectureSession; sms_sent: number }> {
  return handleJson(
    await fetch(`/api/lectures/${lectureId}/venue`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        new_venue_id: newVenueId,
        change_note: changeNote,
        notify_sms: notifySms,
      }),
    })
  );
}

export async function fetchSubscriptions(): Promise<StudentSubscription[]> {
  return handleJson(await fetch("/api/subscriptions"));
}

export async function saveSubscription(payload: {
  student_name: string;
  index_number: string;
  phone_number: string;
  program: string;
  year_level: number;
  origin_building_id: string;
  lead_minutes: number;
}): Promise<StudentSubscription> {
  return handleJson(
    await fetch("/api/subscriptions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function sendDirectionsSms(payload: {
  phone_number: string;
  from_id?: string;
  from_lat?: number;
  from_lng?: number;
  to_venue_id?: number;
  to_building_id?: string;
}): Promise<SmsMessageLog> {
  return handleJson(
    await fetch("/api/sms/send-directions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function triggerLectureReminder(
  lectureId: number,
  customNote = ""
): Promise<{ sent_count: number; logs: SmsMessageLog[] }> {
  return handleJson(
    await fetch("/api/sms/trigger-reminder", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lecture_id: lectureId, custom_note: customNote }),
    })
  );
}

export async function sendInboundSms(
  phoneNumber: string,
  message: string
): Promise<SmsMessageLog> {
  return handleJson(
    await fetch("/api/sms/inbound", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone_number: phoneNumber, message }),
    })
  );
}

export async function fetchSmsLogs(): Promise<SmsMessageLog[]> {
  return handleJson(await fetch("/api/sms/logs"));
}
