import { Appointment } from "../services/api";

type Props = {
  appointments: Appointment[];
  loading?: boolean;
};

export function AppointmentCard({ appointments, loading }: Props) {
  if (loading) {
    return <p className="text-sm text-slate-500">Loading appointments...</p>;
  }

  if (!appointments.length) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-4 text-sm text-slate-500">
        No appointments yet. Ask the assistant to book one.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {appointments.map((apt) => (
        <div key={apt.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-slate-800">{apt.department}</h3>
            <span
              className={`rounded-full px-2 py-0.5 text-xs ${
                apt.status === "confirmed" ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-600"
              }`}
            >
              {apt.status}
            </span>
          </div>
          <p className="mt-2 text-sm text-slate-600">{apt.doctor || "Assigned doctor"}</p>
          <p className="text-sm text-slate-600">
            {apt.appointment_date} at {apt.slot}
          </p>
          <p className="mt-1 text-xs text-slate-400">ID: APT{apt.id}</p>
        </div>
      ))}
    </div>
  );
}
