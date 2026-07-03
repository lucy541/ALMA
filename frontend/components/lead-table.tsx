"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import {
  ApiError,
  Lead,
  LeadState,
  listLeads,
  logout,
  markLeadReachedOut,
  resumeUrl,
} from "@/lib/api";

const FILTERS: Array<LeadState | "ALL"> = ["ALL", "PENDING", "REACHED_OUT"];

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(value),
  );
}

export function LeadTable() {
  const router = useRouter();
  const [filter, setFilter] = useState<LeadState | "ALL">("ALL");
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const load = useCallback(async (nextFilter: LeadState | "ALL") => {
    setIsLoading(true);
    setError(null);
    try {
      const page = await listLeads(nextFilter === "ALL" ? undefined : nextFilter);
      setLeads(page.items);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        router.push("/login");
        return;
      }
      setError(e instanceof ApiError ? e.message : "Could not load leads.");
    } finally {
      setIsLoading(false);
    }
  }, [router]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load(filter);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [filter, load]);

  async function markReachedOut(leadId: string) {
    try {
      const updated = await markLeadReachedOut(leadId);
      setLeads((current) => current.map((lead) => (lead.id === leadId ? updated : lead)));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not update lead.");
    }
  }

  async function signOut() {
    await logout();
    router.push("/login");
    router.refresh();
  }

  return (
    <section className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-line pb-5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex gap-2">
          {FILTERS.map((item) => (
            <button
              className={`rounded-md border px-3 py-2 text-sm font-medium ${
                filter === item ? "border-ink bg-ink text-white" : "border-line bg-white text-ink"
              }`}
              key={item}
              onClick={() => setFilter(item)}
              type="button"
            >
              {item === "ALL" ? "All" : item.replace("_", " ")}
            </button>
          ))}
        </div>
        <button className="text-sm font-semibold text-clay" onClick={signOut} type="button">
          Logout
        </button>
      </div>

      {error ? <p className="rounded-md bg-red-50 p-3 text-sm text-red-800">{error}</p> : null}
      {isLoading ? <p className="text-sm text-slate-600">Loading leads...</p> : null}

      <div className="overflow-x-auto rounded-lg border border-line bg-white">
        <table className="min-w-full divide-y divide-line text-sm">
          <thead className="bg-mist text-left text-xs uppercase tracking-[0.08em] text-slate-600">
            <tr>
              <th className="px-4 py-3">Lead</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">State</th>
              <th className="px-4 py-3">Created</th>
              <th className="px-4 py-3">Resume</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {leads.map((lead) => (
              <tr key={lead.id}>
                <td className="px-4 py-3 font-medium text-ink">
                  {lead.first_name} {lead.last_name}
                </td>
                <td className="px-4 py-3 text-slate-700">{lead.email}</td>
                <td className="px-4 py-3">{lead.state.replace("_", " ")}</td>
                <td className="px-4 py-3 text-slate-700">{formatDate(lead.created_at)}</td>
                <td className="px-4 py-3">
                  <a className="font-semibold text-sage" href={resumeUrl(lead.id)}>
                    Download
                  </a>
                </td>
                <td className="px-4 py-3">
                  {lead.state === "PENDING" ? (
                    <button
                      className="rounded-md bg-ink px-3 py-2 text-xs font-semibold text-white"
                      onClick={() => void markReachedOut(lead.id)}
                      type="button"
                    >
                      Mark reached out
                    </button>
                  ) : (
                    <span className="text-slate-500">Done</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!isLoading && leads.length === 0 ? (
          <p className="px-4 py-8 text-center text-sm text-slate-600">No leads found.</p>
        ) : null}
      </div>
    </section>
  );
}
