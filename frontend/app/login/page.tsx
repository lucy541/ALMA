import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-8">
      <section className="w-full max-w-md rounded-lg border border-line bg-white p-6 shadow-panel">
        <div className="mb-6 border-b border-line pb-5">
          <p className="text-sm font-semibold uppercase tracking-[0.14em] text-sage">
            ALMA Admin
          </p>
          <h1 className="mt-3 text-3xl font-semibold text-ink">Attorney login</h1>
        </div>
        <LoginForm />
      </section>
    </main>
  );
}
