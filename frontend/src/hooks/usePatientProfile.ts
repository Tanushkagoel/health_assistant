export type DetectedPatient = {
  name?: string | null;
  doctor?: string | null;
  clinic?: string | null;
  date?: string | null;
};

export type QuickAction = {
  label: string;
  message: string;
  requiresPhone?: boolean;
};

export const PATIENT_STORAGE_KEY = "healthcare_patient_profile";

export const QUICK_ACTIONS: QuickAction[] = [
  {
    label: "Book appointment",
    message: "Book a general physician appointment for me tomorrow",
    requiresPhone: true,
  },
  {
    label: "My appointments",
    message: "Show my appointment history",
    requiresPhone: true,
  },
  {
    label: "Insurance FAQ",
    message: "What is covered under my clinic insurance policy?",
  },
  {
    label: "Symptoms check",
    message: "What are common flu symptoms and when should I see a doctor?",
  },
];

export function loadStoredPatient(): { name: string; phone: string; email: string } {
  try {
    const raw = localStorage.getItem(PATIENT_STORAGE_KEY);
    if (!raw) return { name: "", phone: "", email: "" };
    return JSON.parse(raw);
  } catch {
    return { name: "", phone: "", email: "" };
  }
}

export function saveStoredPatient(profile: { name: string; phone: string; email: string }) {
  localStorage.setItem(PATIENT_STORAGE_KEY, JSON.stringify(profile));
}
