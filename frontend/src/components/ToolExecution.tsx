import { ToolEvent } from "../services/api";

const STATUS_LABELS: Record<string, string> = {
  running: "In progress",
  completed: "Completed",
};

const TOOL_LABELS: Record<string, string> = {
  fetch_slots: "Fetching available slots...",
  book_appointment: "Booking appointment...",
  cancel_appointment: "Cancelling appointment...",
  modify_appointment: "Rescheduling appointment...",
  retrieve_appointments: "Retrieving appointment history...",
  retrieve_documents: "Retrieving documents...",
  summarize_conversation: "Generating summary...",
  analyze_document: "Analyzing document/image with vision...",
};

type Props = {
  events: ToolEvent[];
};

export function ToolExecution({ events }: Props) {
  if (!events.length) return null;

  return (
    <div className="space-y-2">
      {events.map((event, idx) => (
        <div
          key={`${event.tool}-${idx}`}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm shadow-sm"
        >
          <div className="flex items-center gap-2">
            <span
              className={`h-2 w-2 rounded-full ${
                event.status === "completed" ? "bg-emerald-500" : "bg-amber-400 animate-pulse"
              }`}
            />
            <span className="font-medium text-slate-700">
              {event.message || TOOL_LABELS[event.tool] || event.tool}
            </span>
            <span className="ml-auto text-xs text-slate-500">{STATUS_LABELS[event.status] || event.status}</span>
          </div>
          {event.output != null && (
            <pre className="mt-2 overflow-x-auto rounded bg-slate-50 p-2 text-xs text-slate-600">
              {typeof event.output === "string" ? event.output : JSON.stringify(event.output, null, 2)}
            </pre>
          )}
        </div>
      ))}
    </div>
  );
}
