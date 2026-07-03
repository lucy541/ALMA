import { Lead } from "@/lib/api";

type LeadFormStatusProps = {
  createdLead: Lead | null;
  formError?: string;
};

export function LeadFormStatus({ createdLead, formError }: LeadFormStatusProps) {
  return (
    <>
      {createdLead ? (
        <div
          className="mb-5 rounded-md border border-sage bg-mist px-4 py-3 text-sm text-ink"
          role="status"
        >
          Received inquiry for {createdLead.first_name} {createdLead.last_name}. A
          confirmation email has been queued.
        </div>
      ) : null}

      {formError ? (
        <div className="mb-5 rounded-md border border-clay bg-red-50 px-4 py-3 text-sm text-red-900">
          {formError}
        </div>
      ) : null}
    </>
  );
}
