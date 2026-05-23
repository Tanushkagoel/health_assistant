import { useEffect, useState } from "react";
import { QUICK_ACTIONS, loadStoredPatient, saveStoredPatient } from "../hooks/usePatientProfile";
import { DetectedPatient, PatientProfile, fetchPatientProfile, savePatientProfile } from "../services/api";

type Props = {
  name: string;
  phone: string;
  email: string;
  onNameChange: (value: string) => void;
  onPhoneChange: (value: string) => void;
  onEmailChange: (value: string) => void;
  onQuickAction: (message: string) => void;
  detectedPatient?: DetectedPatient | null;
  disabled?: boolean;
};

export function PatientDetailsPanel({
  name,
  phone,
  email,
  onNameChange,
  onPhoneChange,
  onEmailChange,
  onQuickAction,
  detectedPatient,
  disabled,
}: Props) {
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [loading, setLoading] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const stored = loadStoredPatient();
    if (!name && stored.name) onNameChange(stored.name);
    if (!phone && stored.phone) onPhoneChange(stored.phone);
    if (!email && stored.email) onEmailChange(stored.email);
  }, []);

  useEffect(() => {
    if (detectedPatient?.name && !name) {
      onNameChange(detectedPatient.name);
    }
  }, [detectedPatient, name, onNameChange]);

  useEffect(() => {
    if (!phone && !email) {
      setProfile(null);
      return;
    }

    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const data = await fetchPatientProfile(phone || undefined, email || undefined, name || undefined);
        setProfile(data);
      } catch {
        setProfile(null);
      } finally {
        setLoading(false);
      }
    }, 400);

    return () => clearTimeout(timer);
  }, [phone, email, name]);

  const handleSave = async () => {
    saveStoredPatient({ name, phone, email });
    if (phone || email) {
      const data = await savePatientProfile({ name: name || null, phone: phone || null, email: email || null });
      setProfile(data);
    }
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const canUseAppointments = Boolean(phone.trim());

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-slate-800">Patient Details</h2>
        {profile?.profile_complete ? (
          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs text-emerald-700">Active profile</span>
        ) : (
          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-700">Incomplete</span>
        )}
      </div>

      <p className="mt-1 text-xs text-slate-500">
        Used to identify you, book appointments, and load your history.
      </p>

      <div className="mt-3 space-y-2">
        <input
          value={name}
          onChange={(e) => onNameChange(e.target.value)}
          placeholder="Name"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-clinic-500"
          disabled={disabled}
        />
        <input
          value={phone}
          onChange={(e) => onPhoneChange(e.target.value)}
          placeholder="Phone (required for booking)"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-clinic-500"
          disabled={disabled}
        />
        <input
          value={email}
          onChange={(e) => onEmailChange(e.target.value)}
          placeholder="Email"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-clinic-500"
          disabled={disabled}
        />
      </div>

      {detectedPatient?.name ? (
        <div className="mt-3 rounded-lg border border-clinic-100 bg-clinic-50 px-3 py-2 text-xs text-clinic-800">
          Detected from upload: <strong>{detectedPatient.name}</strong>
          {detectedPatient.doctor ? ` · ${detectedPatient.doctor}` : ""}
        </div>
      ) : null}

      {loading ? (
        <p className="mt-3 text-xs text-slate-500">Loading profile...</p>
      ) : profile && (phone || email) ? (
        <div className="mt-3 grid grid-cols-2 gap-2 text-center">
          <div className="rounded-lg bg-slate-50 p-2">
            <p className="text-lg font-semibold text-slate-800">{profile.upcoming_appointments}</p>
            <p className="text-xs text-slate-500">Upcoming</p>
          </div>
          <div className="rounded-lg bg-slate-50 p-2">
            <span className="block text-lg font-semibold text-slate-800">{profile.total_appointments}</span>
            <span className="text-xs text-slate-500">Total visits</span>
          </div>
          {profile.next_appointment_date ? (
            <div className="col-span-2 rounded-lg bg-clinic-50 p-2 text-xs text-clinic-800">
              Next: {profile.next_appointment_department} on {profile.next_appointment_date}
            </div>
          ) : null}
        </div>
      ) : null}

      <button
        type="button"
        onClick={handleSave}
        disabled={disabled || (!phone && !email)}
        className="mt-3 w-full rounded-lg bg-clinic-600 py-2 text-sm font-medium text-white hover:bg-clinic-700 disabled:opacity-50"
      >
        {saved ? "Profile saved" : "Save profile"}
      </button>

      <div className="mt-4">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Quick actions</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {QUICK_ACTIONS.map((action) => (
            <button
              key={action.label}
              type="button"
              disabled={disabled || (action.requiresPhone && !canUseAppointments)}
              onClick={() => onQuickAction(action.message)}
              className="rounded-full border border-slate-200 px-3 py-1 text-xs text-slate-700 hover:border-clinic-400 hover:text-clinic-700 disabled:opacity-40"
              title={action.requiresPhone && !canUseAppointments ? "Add phone number first" : action.label}
            >
              {action.label}
            </button>
          ))}
        </div>
      </div>

      {!canUseAppointments ? (
        <p className="mt-3 text-xs text-amber-600">Add your phone number to book appointments and view history.</p>
      ) : null}
    </div>
  );
}
