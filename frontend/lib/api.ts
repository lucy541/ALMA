export type LeadState = "PENDING" | "REACHED_OUT";

export type Lead = {
  id: string;
  first_name: string;
  last_name: string;
  email: string;
  state: LeadState;
  resume_mime: string;
  created_at: string;
  updated_at: string;
};

export type LeadPage = {
  items: Lead[];
  total: number;
  limit: number;
  offset: number;
};

export type LoginInput = {
  email: string;
  password: string;
};

export type CurrentUser = {
  id: string;
  email: string;
};

export type LeadCreateInput = {
  firstName: string;
  lastName: string;
  email: string;
  resume: File;
};

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
  /\/$/,
  "",
);

function errorMessage(detail: unknown): string {
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "object" && item !== null && "msg" in item) {
          return String(item.msg);
        }
        return "Invalid form value.";
      })
      .join(" ");
  }
  return "The request could not be completed.";
}

async function jsonOrError<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail: unknown = null;
    try {
      detail = (await response.json()).detail;
    } catch {
      detail = null;
    }
    throw new ApiError(response.status, errorMessage(detail));
  }
  return (await response.json()) as T;
}

export async function createLead(input: LeadCreateInput): Promise<Lead> {
  const form = new FormData();
  form.append("first_name", input.firstName);
  form.append("last_name", input.lastName);
  form.append("email", input.email);
  form.append("resume", input.resume);

  const response = await fetch(`${API_BASE_URL}/api/leads`, {
    method: "POST",
    body: form,
  });

  return jsonOrError<Lead>(response);
}

export async function login(input: LoginInput): Promise<CurrentUser> {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const data = await jsonOrError<{ user_id: string; email: string }>(response);
  return { id: data.user_id, email: data.email };
}

export async function logout(): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/auth/logout`, {
    method: "POST",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(response.status, "Logout failed.");
  }
}

export async function listLeads(state?: LeadState): Promise<LeadPage> {
  const params = new URLSearchParams({ limit: "100", offset: "0" });
  if (state) {
    params.set("state", state);
  }
  const response = await fetch(`${API_BASE_URL}/api/leads?${params}`, {
    credentials: "include",
  });
  return jsonOrError<LeadPage>(response);
}

export async function markLeadReachedOut(leadId: string): Promise<Lead> {
  const response = await fetch(`${API_BASE_URL}/api/leads/${leadId}`, {
    method: "PATCH",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ state: "REACHED_OUT" }),
  });
  return jsonOrError<Lead>(response);
}

export function resumeUrl(leadId: string): string {
  return `${API_BASE_URL}/api/leads/${leadId}/resume`;
}
