import type {
  Category,
  DashboardOverview,
  EmailDetail,
  GmailAccountStatus,
  MlEvaluationReport,
  PaginatedEmails,
  SyncLog,
} from "../types/email";
import type {
  JobDiscoveryRun,
  JobListingDetail,
  JobSource,
  JobSyncLog,
  PaginatedJobs,
  UserJobPreference,
} from "../types/jobs";
import type {
  JobAnalysis,
  PaginatedRecommendations,
  UserProfile,
} from "../types/matching";
import type {
  ExtractionRecord,
  PaginatedExtractions,
} from "../types/recruitment";
import type {
  AnalyticsOverview,
  SystemReadiness,
} from "../types/analytics";
import type {
  ApplicationDetail,
  ApplicationStatus,
  PaginatedApplications,
  PendingAssociation,
  UnifiedTimelineItem,
} from "../types/applications";
import type {
  AssessmentItem,
  InterviewItem,
  NotificationFeed,
  NotificationItem,
  ReminderDispatchResult,
  ReminderItem,
  ScheduleOverview,
  ScheduleSyncResult,
  TimezoneSetting,
} from "../types/schedule";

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

  // Phase 2: Job Discovery & Preferences
  getJobs: (params: {
    page?: number;
    page_size?: number;
    search?: string;
    location?: string;
    work_mode?: string;
    employment_type?: string;
    source?: string;
    availability_status?: string;
    skill?: string;
  }) => {
    const sp = new URLSearchParams();
    if (params.page) sp.set("page", String(params.page));
    if (params.page_size) sp.set("page_size", String(params.page_size));
    if (params.search) sp.set("search", params.search);
    if (params.location) sp.set("location", params.location);
    if (params.work_mode) sp.set("work_mode", params.work_mode);
    if (params.employment_type) sp.set("employment_type", params.employment_type);
    if (params.source) sp.set("source", params.source);
    if (params.availability_status) sp.set("availability_status", params.availability_status);
    if (params.skill) sp.set("skill", params.skill);
    return requestJson<PaginatedJobs>(`${API_BASE}/jobs?${sp.toString()}`);
  },

  discoverJobs: (payload: {
    keywords?: string;
    location?: string;
    employment_type?: string;
    work_mode?: string;
    sources?: string[];
    limit_per_source?: number;
    bypass_cache?: boolean;
  }) =>
    requestJson<JobDiscoveryRun>(`${API_BASE}/jobs/discover`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getJobDetail: (jobId: string) =>
    requestJson<JobListingDetail>(`${API_BASE}/jobs/${encodeURIComponent(jobId)}`),

  verifyJobFreshness: (jobId: string) =>
    requestJson<JobListingDetail>(`${API_BASE}/jobs/${encodeURIComponent(jobId)}/verify`, {
      method: "POST",
    }),

  getJobSources: () => requestJson<JobSource[]>(`${API_BASE}/jobs/sources`),

  toggleJobSource: (slug: string, is_enabled: boolean) =>
    requestJson<JobSource>(`${API_BASE}/jobs/sources/${encodeURIComponent(slug)}`, {
      method: "PATCH",
      body: JSON.stringify({ is_enabled }),
    }),

  getJobSyncLogs: (limit = 15) =>
    requestJson<JobSyncLog[]>(`${API_BASE}/jobs/sync/logs?limit=${limit}`),

  getJobPreferences: () => requestJson<UserJobPreference>(`${API_BASE}/jobs/preferences`),

  updateJobPreferences: (payload: Omit<UserJobPreference, "updated_at">) =>
    requestJson<UserJobPreference>(`${API_BASE}/jobs/preferences`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  // Phase 3: User Profile & Intelligent Job Matching
  getProfile: () => requestJson<UserProfile>(`${API_BASE}/profile`),

  updateProfile: (
    payload: Omit<UserProfile, "user_id" | "email" | "updated_at">
  ) =>
    requestJson<UserProfile>(`${API_BASE}/profile`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  recomputeMatches: () =>
    requestJson<{ jobs_analyzed: number; top_score: number | null; computed_at: string }>(
      `${API_BASE}/jobs/match/recompute`,
      { method: "POST" }
    ),

  getRecommendedJobs: (params: {
    page?: number;
    page_size?: number;
    min_score?: number;
    work_mode?: string;
    search?: string;
  }) => {
    const sp = new URLSearchParams();
    if (params.page) sp.set("page", String(params.page));
    if (params.page_size) sp.set("page_size", String(params.page_size));
    if (params.min_score !== undefined) sp.set("min_score", String(params.min_score));
    if (params.work_mode) sp.set("work_mode", params.work_mode);
    if (params.search) sp.set("search", params.search);
    return requestJson<PaginatedRecommendations>(`${API_BASE}/jobs/recommended?${sp.toString()}`);
  },

  getJobAnalysis: (jobId: string) =>
    requestJson<JobAnalysis>(`${API_BASE}/jobs/${encodeURIComponent(jobId)}/analysis`),

  // Phase 4: Recruitment Intent & Entity Extraction
  getExtractions: (params: {
    page?: number;
    page_size?: number;
    intent?: string;
    verified_only?: boolean;
    search?: string;
  }) => {
    const sp = new URLSearchParams();
    if (params.page) sp.set("page", String(params.page));
    if (params.page_size) sp.set("page_size", String(params.page_size));
    if (params.intent) sp.set("intent", params.intent);
    if (params.verified_only !== undefined) sp.set("verified_only", String(params.verified_only));
    if (params.search) sp.set("search", params.search);
    return requestJson<PaginatedExtractions>(`${API_BASE}/recruitment/extractions?${sp.toString()}`);
  },

  extractAllRecruitment: () =>
    requestJson<{ processed: number; extracted: number; skipped: number }>(
      `${API_BASE}/recruitment/extract-all`,
      { method: "POST" }
    ),

  correctExtraction: (
    extractionId: string,
    payload: {
      corrected_fields: Record<string, unknown>;
      recruitment_stage?: string;
      correction_notes?: string;
    }
  ) =>
    requestJson<ExtractionRecord>(
      `${API_BASE}/recruitment/extractions/${encodeURIComponent(extractionId)}/correct`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  // Phase 5: Unified Job Application Lifecycle
  getApplications: (params: {
    page?: number;
    page_size?: number;
    status?: string;
    search?: string;
  }) => {
    const sp = new URLSearchParams();
    if (params.page) sp.set("page", String(params.page));
    if (params.page_size) sp.set("page_size", String(params.page_size));
    if (params.status) sp.set("status", params.status);
    if (params.search) sp.set("search", params.search);
    return requestJson<PaginatedApplications>(`${API_BASE}/applications?${sp.toString()}`);
  },

  createApplication: (payload: {
    job_listing_id?: string;
    extraction_record_id?: string;
    company_name?: string;
    role_title?: string;
    external_job_ref?: string;
    location?: string;
    job_url?: string;
    status?: ApplicationStatus;
    notes?: string;
  }) =>
    requestJson<ApplicationDetail>(`${API_BASE}/applications`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getApplicationDetail: (applicationId: string) =>
    requestJson<ApplicationDetail>(`${API_BASE}/applications/${encodeURIComponent(applicationId)}`),

  updateApplication: (
    applicationId: string,
    payload: {
      company_name?: string;
      role_title?: string;
      external_job_ref?: string;
      status?: ApplicationStatus;
      notes?: string;
      status_note?: string;
    }
  ) =>
    requestJson<ApplicationDetail>(`${API_BASE}/applications/${encodeURIComponent(applicationId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  addApplicationEvent: (
    applicationId: string,
    payload: {
      event_type: string;
      title: string;
      round_number?: number;
      new_status?: ApplicationStatus;
      notes?: string;
    }
  ) =>
    requestJson<ApplicationDetail>(
      `${API_BASE}/applications/${encodeURIComponent(applicationId)}/events`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  syncAssociations: () =>
    requestJson<{
      evaluated: number;
      auto_linked: number;
      needs_confirmation: number;
      unlinked: number;
    }>(`${API_BASE}/applications/associations/sync`, { method: "POST" }),

  getPendingAssociations: () =>
    requestJson<PendingAssociation[]>(`${API_BASE}/applications/associations/pending`),

  resolveAssociation: (
    associationId: string,
    payload: {
      action: "link_existing" | "create_application" | "reject";
      application_id?: string;
      company_name?: string;
      role_title?: string;
      initial_status?: ApplicationStatus;
    }
  ) =>
    requestJson<{ status: string; application_id?: string }>(
      `${API_BASE}/applications/associations/${encodeURIComponent(associationId)}/resolve`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  getUnifiedTimeline: (limit = 100) =>
    requestJson<UnifiedTimelineItem[]>(`${API_BASE}/applications/timeline/all?limit=${limit}`),

  // Phase 6: Assessments, Interviews, Reminders & Notifications
  getScheduleOverview: () =>
    requestJson<ScheduleOverview>(`${API_BASE}/schedule/overview`),

  getTimezoneSetting: () =>
    requestJson<TimezoneSetting>(`${API_BASE}/schedule/timezone`),

  updateTimezoneSetting: (timezone: string) =>
    requestJson<TimezoneSetting>(`${API_BASE}/schedule/timezone`, {
      method: "PUT",
      body: JSON.stringify({ timezone }),
    }),

  syncScheduleFromEmails: () =>
    requestJson<ScheduleSyncResult>(`${API_BASE}/schedule/sync`, { method: "POST" }),

  getAssessments: (status?: string) => {
    const sp = status ? `?status=${encodeURIComponent(status)}` : "";
    return requestJson<AssessmentItem[]>(`${API_BASE}/schedule/assessments${sp}`);
  },

  createAssessment: (payload: {
    application_id: string;
    title: string;
    assessment_type?: string;
    platform?: string;
    assessment_link?: string;
    deadline_at?: string;
    source_timezone?: string;
    duration_minutes?: number;
    notes?: string;
  }) =>
    requestJson<AssessmentItem>(`${API_BASE}/schedule/assessments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  completeAssessment: (assessmentId: string) =>
    requestJson<AssessmentItem>(
      `${API_BASE}/schedule/assessments/${encodeURIComponent(assessmentId)}/complete`,
      { method: "POST" }
    ),

  cancelAssessment: (assessmentId: string) =>
    requestJson<AssessmentItem>(
      `${API_BASE}/schedule/assessments/${encodeURIComponent(assessmentId)}/cancel`,
      { method: "POST" }
    ),

  getInterviews: (status?: string) => {
    const sp = status ? `?status=${encodeURIComponent(status)}` : "";
    return requestJson<InterviewItem[]>(`${API_BASE}/schedule/interviews${sp}`);
  },

  createInterview: (payload: {
    application_id: string;
    round_number?: number;
    interview_type?: string;
    title: string;
    scheduled_at?: string;
    duration_minutes?: number;
    source_timezone?: string;
    meeting_link?: string;
    location_or_mode?: string;
    interviewer_name?: string;
    notes?: string;
  }) =>
    requestJson<InterviewItem>(`${API_BASE}/schedule/interviews`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  rescheduleInterview: (
    interviewId: string,
    payload: {
      new_scheduled_at: string;
      duration_minutes?: number;
      source_timezone?: string;
      meeting_link?: string;
      reason?: string;
    }
  ) =>
    requestJson<InterviewItem>(
      `${API_BASE}/schedule/interviews/${encodeURIComponent(interviewId)}/reschedule`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  completeInterview: (interviewId: string) =>
    requestJson<InterviewItem>(
      `${API_BASE}/schedule/interviews/${encodeURIComponent(interviewId)}/complete`,
      { method: "POST" }
    ),

  cancelInterview: (interviewId: string, reason?: string) =>
    requestJson<InterviewItem>(
      `${API_BASE}/schedule/interviews/${encodeURIComponent(interviewId)}/cancel`,
      {
        method: "POST",
        body: JSON.stringify({ reason }),
      }
    ),

  getReminders: (status?: string) => {
    const sp = status ? `?status=${encodeURIComponent(status)}` : "";
    return requestJson<ReminderItem[]>(`${API_BASE}/schedule/reminders${sp}`);
  },

  createReminder: (payload: {
    application_id?: string;
    assessment_id?: string;
    interview_id?: string;
    reminder_type?: string;
    title: string;
    message?: string;
    trigger_at: string;
    source_timezone?: string;
  }) =>
    requestJson<ReminderItem>(`${API_BASE}/schedule/reminders`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  dismissReminder: (reminderId: string) =>
    requestJson<ReminderItem>(
      `${API_BASE}/schedule/reminders/${encodeURIComponent(reminderId)}/dismiss`,
      { method: "POST" }
    ),

  dispatchReminders: () =>
    requestJson<ReminderDispatchResult>(`${API_BASE}/schedule/reminders/dispatch`, {
      method: "POST",
    }),

  getNotifications: (unreadOnly = false) =>
    requestJson<NotificationFeed>(
      `${API_BASE}/schedule/notifications?unread_only=${String(unreadOnly)}`
    ),

  markNotificationRead: (notificationId: string) =>
    requestJson<NotificationItem>(
      `${API_BASE}/schedule/notifications/${encodeURIComponent(notificationId)}/read`,
      { method: "POST" }
    ),

  markAllNotificationsRead: () =>
    requestJson<{ marked_read: number }>(`${API_BASE}/schedule/notifications/read-all`, {
      method: "POST",
    }),

  // Phase 7: Analytics & System Readiness
  getAnalyticsOverview: (days = 30) =>
    requestJson<AnalyticsOverview>(`${API_BASE}/analytics/overview?days=${days}`),

  getAnalyticsExportUrl: (
    dataset: "applications" | "jobs" | "schedule" | "summary",
    format: "csv" | "json"
  ) => `${API_BASE}/analytics/export?dataset=${dataset}&format=${format}`,

  getSystemStatus: () =>
    requestJson<SystemReadiness>(`${API_BASE}/system/status`),
};

