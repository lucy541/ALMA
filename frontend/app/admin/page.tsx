import { LeadTable } from "@/components/lead-table";

export default function AdminPage() {
  return (
    <main className="min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
        <div className="mb-6">
          <p className="text-sm font-semibold uppercase tracking-[0.14em] text-sage">
            ALMA Admin
          </p>
          <h1 className="mt-3 text-3xl font-semibold text-ink">Lead review</h1>
        </div>
        <LeadTable />
      </div>
    </main>
  );
}
