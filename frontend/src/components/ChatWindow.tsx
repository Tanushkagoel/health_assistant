import { FormEvent, useEffect, useRef, useState } from "react";
import { AgentEvent, ChatResponse, DetectedPatient, fetchAppointments, sendChat, sendChatWithUpload } from "../services/api";
import { AppointmentCard } from "./AppointmentCard";
import { MessageBubble } from "./MessageBubble";
import { PatientDetailsPanel } from "./PatientDetailsPanel";
import { ToolExecution } from "./ToolExecution";
import { UploadPanel } from "./UploadPanel";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  toolEvents?: ChatResponse["tool_events"];
  agentEvents?: AgentEvent[];
  routedTo?: string | null;
};

export function ChatWindow() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "Hello! I'm your healthcare assistant. I can answer FAQs, book appointments, analyze documents, and summarize reports.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string>();
  const [phone, setPhone] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [appointments, setAppointments] = useState<Awaited<ReturnType<typeof fetchAppointments>>>([]);
  const [appointmentsLoading, setAppointmentsLoading] = useState(false);
  const [detectedPatient, setDetectedPatient] = useState<DetectedPatient | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const loadAppointments = async () => {
    if (!phone && !email) return;
    setAppointmentsLoading(true);
    try {
      const data = await fetchAppointments(phone || undefined, email || undefined);
      setAppointments(data);
    } finally {
      setAppointmentsLoading(false);
    }
  };

  useEffect(() => {
    loadAppointments();
  }, [phone, email]);

  const handleResponse = async (userMessage: string, data: ChatResponse) => {
    setSessionId(data.session_id);
    if (data.detected_patient?.name) {
      setDetectedPatient(data.detected_patient);
      if (!name) setName(data.detected_patient.name);
    }
    if (data.patient_profile?.phone && !phone) setPhone(data.patient_profile.phone);
    if (data.patient_profile?.name && !name) setName(data.patient_profile.name || "");
    setMessages((prev) => [
      ...prev,
      { role: "user", content: userMessage },
      {
        role: "assistant",
        content: data.response,
        toolEvents: data.tool_events,
        agentEvents: data.agent_events,
        routedTo: data.routed_to,
      },
    ]);
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const userMessage = input.trim();
    setInput("");
    setLoading(true);
    try {
      const data = await sendChat({
        message: userMessage,
        session_id: sessionId,
        phone: phone || undefined,
        email: email || undefined,
        name: name || undefined,
      });
      handleResponse(userMessage, data);
      await loadAppointments();
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "user", content: userMessage },
        { role: "assistant", content: "Sorry, something went wrong. Please try again." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const runQuickAction = async (message: string) => {
    if (loading) return;
    setLoading(true);
    try {
      const data = await sendChat({
        message,
        session_id: sessionId,
        phone: phone || undefined,
        email: email || undefined,
        name: name || undefined,
      });
      handleResponse(message, data);
      await loadAppointments();
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (file: File, defaultMessage?: string) => {
    const question =
      input.trim() ||
      defaultMessage ||
      "Analyze this uploaded healthcare document and summarize key details.";
    if (input.trim()) setInput("");
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("message", question);
      if (sessionId) formData.append("session_id", sessionId);
      if (phone) formData.append("phone", phone);
      if (email) formData.append("email", email);
      if (name) formData.append("name", name);

      const data = await sendChatWithUpload(formData);
      handleResponse(`${question} (${file.name})`, data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid min-h-screen grid-cols-1 gap-6 p-4 lg:grid-cols-[1fr_320px] lg:p-6">
      <section className="flex min-h-[80vh] flex-col rounded-2xl border border-slate-200 bg-white shadow-sm">
        <header className="border-b border-slate-200 px-6 py-4">
          <h1 className="text-xl font-bold text-slate-900">Healthcare AI Assistant</h1>
          <p className="text-sm text-slate-500">Multi-agent LangGraph workflow with tool execution visibility</p>
        </header>

        <div className="flex-1 space-y-4 overflow-y-auto px-6 py-4">
          {messages.map((msg, idx) => (
            <div key={idx}>
              <MessageBubble role={msg.role} content={msg.content} />
              {msg.role === "assistant" && msg.agentEvents?.length ? (
                <div className="mt-2 flex flex-wrap gap-2">
                  {msg.agentEvents.map((event, i) => (
                    <span key={i} className="rounded-full bg-clinic-50 px-2 py-1 text-xs text-clinic-700">
                      {event.agent}: {event.action}
                    </span>
                  ))}
                </div>
              ) : null}
              {msg.role === "assistant" && msg.routedTo ? (
                <p className="mt-1 text-xs text-slate-400">Routed to: {msg.routedTo} agent</p>
              ) : null}
              {msg.role === "assistant" && msg.toolEvents?.length ? (
                <div className="mt-3">
                  <ToolExecution events={msg.toolEvents} />
                </div>
              ) : null}
            </div>
          ))}
          {loading ? <p className="text-sm text-slate-500">Assistant is thinking...</p> : null}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={submit} className="border-t border-slate-200 p-4">
          <div className="flex gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about symptoms, book an appointment, or upload a report..."
              className="flex-1 rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-clinic-500"
              disabled={loading}
            />
            <button
              type="submit"
              disabled={loading}
              className="rounded-xl bg-clinic-600 px-5 py-3 text-sm font-medium text-white hover:bg-clinic-700 disabled:opacity-60"
            >
              Send
            </button>
          </div>
        </form>
      </section>

      <aside className="space-y-4">
        <PatientDetailsPanel
          name={name}
          phone={phone}
          email={email}
          onNameChange={setName}
          onPhoneChange={setPhone}
          onEmailChange={setEmail}
          onQuickAction={runQuickAction}
          detectedPatient={detectedPatient}
          disabled={loading}
        />

        <UploadPanel onUpload={handleUpload} disabled={loading} />

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="font-semibold text-slate-800">Your Appointments</h2>
          <div className="mt-3">
            <AppointmentCard appointments={appointments} loading={appointmentsLoading} />
          </div>
        </div>
      </aside>
    </div>
  );
}
