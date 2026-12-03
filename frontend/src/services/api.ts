import type {
  Category,
  DashboardOverview,
  EmailDetail,
  GmailAccountStatus,
  MlEvaluationReport,
  PaginatedEmails,
  SyncLog,
} from "../types/email";

const API_BASE = "/api/v1";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) {
        message = String(data.detail);
      }
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

export const mailmindApi = {
  getOverview: () => requestJson<DashboardOverview>(`${API_BASE}/dashboard/overview`),

  getCategories: () => requestJson<Category[]>(`${API_BASE}/categories`),

  getEmails: (params: {
    page?: number;
    page_size?: number;
    category?: string;
    search?: string;
    unread_only?: boolean;
    important_only?: boolean;
    uncertain_only?: boolean;
  }) => {
    const sp = new URLSearchParams();
    if (params.page) sp.set("page", String(params.page));
    if (params.page_size) sp.set("page_size", String(params.page_size));
    if (params.category) sp.set("category", params.category);
    if (params.search) sp.set("search", params.search);
    if (params.unread_only) sp.set("unread_only", "true");
    if (params.important_only) sp.set("important_only", "true");
    if (params.uncertain_only) sp.set("uncertain_only", "true");
    return requestJson<PaginatedEmails>(`${API_BASE}/emails?${sp.toString()}`);
  },

  getEmailDetail: (emailId: string) =>
    requestJson<EmailDetail>(`${API_BASE}/emails/${encodeURIComponent(emailId)}`),

  correctEmailCategory: (
    emailId: string,
    payload: {
      corrected_category_slug: string;
      corrected_labels: string[];
      reason?: string;
    }
  ) =>
    requestJson<EmailDetail>(`${API_BASE}/emails/${encodeURIComponent(emailId)}/correct`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getGmailStatus: () => requestJson<GmailAccountStatus>(`${API_BASE}/auth/gmail/status`),

  getGmailConnectUrl: () => requestJson<{ auth_url: string }>(`${API_BASE}/auth/gmail/connect`),

  disconnectGmail: () =>
    requestJson<GmailAccountStatus>(`${API_BASE}/auth/gmail/disconnect`, {
      method: "POST",
    }),

  triggerSync: (fullSync = false) =>
    requestJson<{ status: string; sync_log_id: string | null; message: string }>(
      `${API_BASE}/sync/trigger?full_sync=${fullSync ? "true" : "false"}`,
      { method: "POST" }
    ),

  getSyncLogs: (limit = 15) => requestJson<SyncLog[]>(`${API_BASE}/sync/logs?limit=${limit}`),

  getMlEvaluation: () => requestJson<MlEvaluationReport>(`${API_BASE}/ml/evaluation`),
};
