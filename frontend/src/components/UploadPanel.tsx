import { useRef } from "react";

type Props = {
  onUpload: (file: File, message: string) => void;
  disabled?: boolean;
};

export function UploadPanel({ onUpload, disabled }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = (file: File | undefined) => {
    if (!file) return;
    onUpload(file, "Analyze this uploaded healthcare document and summarize key details.");
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <h3 className="text-sm font-semibold text-slate-800">Upload Document / Image</h3>
      <p className="mt-1 text-xs text-slate-500">PDF, TXT, PNG, JPG supported. Type a question in chat first, then upload.</p>
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.txt,.png,.jpg,.jpeg,.webp"
        className="mt-3 block w-full text-sm"
        disabled={disabled}
        onChange={(e) => handleFile(e.target.files?.[0])}
      />
    </div>
  );
}
