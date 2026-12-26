import { useState, type FormEvent } from 'react';
import { Check, PhoneCall, X } from 'lucide-react';
import { submitAdmissionEnquiry } from '@/chatbot/chatApi';

interface AdmissionEnquiryCardProps {
  question: string;
  sessionId: string;
  onDismiss: () => void;
  onSubmitted: () => void;
}

export function AdmissionEnquiryCard({
  question,
  sessionId,
  onDismiss,
  onSubmitted,
}: AdmissionEnquiryCardProps) {
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const cleanName = name.trim();
    const digits = phone.replace(/\D/g, '');
    if (cleanName.length < 2) {
      setError('Please enter your full name.');
      return;
    }
    if (digits.length < 10 || digits.length > 15) {
      setError('Please enter a valid 10-digit contact number.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await submitAdmissionEnquiry({
        name: cleanName,
        phone: phone.trim(),
        question,
        session_id: sessionId,
      });
      setSaved(true);
      onSubmitted();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Could not save your details. Please try again.',
      );
    } finally {
      setBusy(false);
    }
  };

  if (saved) {
    return (
      <div
        role="status"
        className="aura-answer-in flex items-center gap-2 rounded-[6px] border border-[#b9dec5] bg-[#eef7f1] px-3 py-2.5 text-[12px] text-[#1b5e36]"
      >
        <Check className="h-4 w-4 shrink-0" strokeWidth={1.8} aria-hidden="true" />
        <span>
          Thank you, <strong>{name.trim()}</strong>. Your contact details have been saved for the
          AIEMS admissions office.
        </span>
      </div>
    );
  }

  return (
    <div className="aura-answer-in rounded-[6px] border border-[#d7dce4] border-l-[3px] border-l-[#f36b3b] bg-white p-3.5">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <PhoneCall className="h-3.5 w-3.5 text-[#192f59]" strokeWidth={1.6} aria-hidden="true" />
          <h3
            className="text-[13px] font-semibold tracking-[-0.01em] text-[#192f59]"
            style={{ fontFamily: 'var(--font-aura-serif)' }}
          >
            Request an Admissions Callback
          </h3>
        </div>
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss admissions enquiry form"
          className="rounded-[4px] p-0.5 text-[#8a94a6] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
        >
          <X className="h-3.5 w-3.5" strokeWidth={1.6} />
        </button>
      </div>

      <p className="mt-1 text-[11px] leading-[1.45] text-[#5b6472]">
        Leave your name and contact number and our admissions office will get in touch.
      </p>

      {error && (
        <p
          role="alert"
          className="mt-2 rounded-[4px] border border-[#e6c4c2] bg-[#fdf5f4] px-2.5 py-1.5 text-[11px] text-[#7c2520]"
        >
          {error}
        </p>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="mt-2.5 space-y-2">
        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Your full name"
          aria-label="Your full name"
          autoComplete="name"
          maxLength={120}
          required
          className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-[#faf9f7] px-2.5 text-[12px] text-[#1c2533] placeholder:text-[#8c95a6] focus:border-[#192f59] focus:bg-white focus:outline-none"
        />
        <input
          type="tel"
          inputMode="tel"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          placeholder="Contact number (e.g. 9876543210)"
          aria-label="Contact number"
          autoComplete="tel"
          maxLength={25}
          required
          className="h-8.5 w-full rounded-[4px] border border-[#cfd5df] bg-[#faf9f7] px-2.5 text-[12px] tabular-nums text-[#1c2533] placeholder:text-[#8c95a6] focus:border-[#192f59] focus:bg-white focus:outline-none"
        />
        <button
          type="submit"
          disabled={busy}
          className="h-8.5 w-full rounded-[4px] bg-[#192f59] text-[12px] font-medium text-white transition-colors hover:bg-[#142442] disabled:opacity-60"
        >
          {busy ? 'Saving…' : 'Submit Details'}
        </button>
      </form>
    </div>
  );
}
