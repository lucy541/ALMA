import { LeadForm } from "@/components/lead-form";

export default function HomePage() {
  return (
    <main className="min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto grid min-h-[calc(100vh-3rem)] w-full max-w-6xl items-center gap-8 lg:grid-cols-[0.9fr_1.1fr]">
        <section className="space-y-6">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.14em] text-sage">
              ALMA Immigration
            </p>
            <h1 className="mt-3 text-4xl font-semibold leading-tight text-ink sm:text-5xl">
              Case inquiry intake
            </h1>
            <p className="mt-4 max-w-xl text-base leading-7 text-slate-700">
              Submit your contact details and resume for attorney review. The intake team
              will confirm receipt and route your information to the right reviewer.
            </p>
          </div>

          <div className="grid gap-3 text-sm text-slate-700 sm:grid-cols-3">
            <div className="border-l-2 border-sage pl-3">
              <span className="block font-semibold text-ink">Secure upload</span>
              PDF, DOC, or DOCX
            </div>
            <div className="border-l-2 border-clay pl-3">
              <span className="block font-semibold text-ink">5 MB max</span>
              Server verified
            </div>
            <div className="border-l-2 border-slate-400 pl-3">
              <span className="block font-semibold text-ink">Fast routing</span>
              Attorney alert sent
            </div>
          </div>
        </section>

        <LeadForm />
      </div>
    </main>
  );
}
