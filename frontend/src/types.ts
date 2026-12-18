export interface Building {
  id: string;
  name: string;
  short_code: string;
  category:
    | "engineering"
    | "auditorium"
    | "hall"
    | "library"
    | "shuttle_hub"
    | "academic";
  latitude: number;
  longitude: number;
  description: string;
  visual_cue: string;
  landmark_road: string;
  image_url: string | null;
  floors: string;
}

export interface VenueRoom {
  id: number;
  room_code: string;
  room_name: string;
  building_id: string;
  building_name: string;
  floor: string;
  capacity: number;
  room_type: string;
  directions_inside: string;
  latitude: number;
  longitude: number;
  image_url: string | null;
}

export interface LectureSession {
  id: number;
  course_code: string;
  course_title: string;
  program: string;
  year_level: number;
  day_of_week: string;
  start_time: string;
  end_time: string;
  lecturer: string;
  venue_id: number;
  room_code: string;
  room_name: string;
  building_id: string;
  building_name: string;
  floor: string;
  image_url: string | null;
  venue_changed: boolean;
  change_note: string;
}

export interface RouteStep {
  instruction: string;
  distance_meters: number;
  duration_minutes: number;
  landmark: string;
  latitude: number;
  longitude: number;
}

export interface RouteResponse {
  origin_name: string;
  destination_name: string;
  destination_room_code: string | null;
  destination_floor: string | null;
  directions_inside: string | null;
  visual_cue: string;
  image_url: string | null;
  total_distance_meters: number;
  estimated_walk_minutes: number;
  recommended_buffer_minutes: number;
  total_leave_ahead_minutes: number;
  polyline: [number, number][];
  steps: RouteStep[];
  sms_summary: string;
}

export interface StudentSubscription {
  id: number;
  student_name: string;
  index_number: string;
  phone_number: string;
  program: string;
  year_level: number;
  origin_building_id: string;
  lead_minutes: number;
  active: boolean;
  created_at: string;
}

export interface SmsMessageLog {
  id: number;
  direction: "outbound" | "inbound";
  phone_number: string;
  message_body: string;
  provider: string;
  status: string;
  category: string;
  created_at: string;
}

export interface HealthStatus {
  status: string;
  campus: string;
  sms_provider: string;
  buildings_count: number;
  venues_count: number;
}
