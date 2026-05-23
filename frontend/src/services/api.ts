const API_BASE = import.meta.env.VITE_API_URL || "/api";

export type ToolEvent = {
  tool: string;
  status: string;
  input?: Record<string, unknown> | null;
  output?: unknown;
  message?: string | null;
};

export type AgentEvent = {
  agent: string;
  action: string;
};

export type ChatResponse = {
  response: string;
  session_id: string;
  routed_to?: string | null;
  tool_events: ToolEvent[];
  agent_events: AgentEvent[];
  detected_patient?: DetectedPatient | null;
  patient_profile?: PatientProfile | null;
};

export type PatientProfile = {
  name: string | null;
  phone: string | null;
  email: string | null;
  total_appointments: number;
  upcoming_appointments: number;
  next_appointment_date: string | null;
  next_appointment_department: string | null;
  profile_complete: boolean;
};

export type DetectedPatient = {
  name?: string | null;
  doctor?: string | null;
  clinic?: string | null;
  date?: string | null;
};

export type Appointment = {
  id: number;
  patient_name?: string | null;
  phone?: string | null;
  department: string;
  doctor?: string | null;
  appointment_date: string;
  slot: string;
  status: string;
};

export async function sendChat(payload: {
  message: string;
  session_id?: string;
  phone?: string;
  email?: string;
  name?: string;
}): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Chat request failed");
  return res.json();
}

export async function sendChatWithUpload(formData: FormData): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) throw new Error("Upload chat request failed");
  return res.json();
}

export async function fetchAppointments(phone?: string, email?: string): Promise<Appointment[]> {
  const params = new URLSearchParams();
  if (phone) params.set("phone", phone);
  if (email) params.set("email", email);
  const res = await fetch(`${API_BASE}/appointments?${params.toString()}`);
  if (!res.ok) throw new Error("Failed to fetch appointments");
  return res.json();
}

export async function fetchPatientProfile(
  phone?: string,
  email?: string,
  name?: string,
): Promise<PatientProfile> {
  const params = new URLSearchParams();
  if (phone) params.set("phone", phone);
  if (email) params.set("email", email);
  if (name) params.set("name", name);
  const res = await fetch(`${API_BASE}/patients/profile?${params.toString()}`);
  if (!res.ok) throw new Error("Failed to fetch patient profile");
  return res.json();
}

export async function savePatientProfile(payload: {
  name?: string | null;
  phone?: string | null;
  email?: string | null;
}): Promise<PatientProfile> {
  const res = await fetch(`${API_BASE}/patients/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to save patient profile");
  return res.json();
}
