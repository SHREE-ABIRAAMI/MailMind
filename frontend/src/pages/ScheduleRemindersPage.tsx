import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Bell,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  ExternalLink,
  Globe,
  Plus,
  RefreshCw,
  Video,
  XCircle,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type { ApplicationSummary } from "../types/applications";
import type {
  AssessmentItem,
  InterviewItem,
  NotificationFeed,
  ReminderItem,
  ScheduleOverview,
  TimezoneSetting,
} from "../types/schedule";

interface ScheduleRemindersPageProps {
  onSelectApplication: (applicationId: string) => void;
  onNotificationsUpdated?: () => void;
  refreshToken?: number;
}

type ScheduleTab = "interviews" | "assessments" | "reminders" | "notifications";

const statusBadgeStyle = (status: string): string => {
  switch (status) {
    case "completed":
    case "sent":
      return "bg-emerald-50 text-emerald-700 border-emerald-200";
    case "rescheduled":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "overdue":
    case "failed":
      return "bg-red-50 text-red-700 border-red-200";
    case "cancelled":
    case "dismissed":
    case "skipped":
      return "bg-slate-100 text-slate-600 border-slate-200";
    default:
      return "bg-brand-50 text-brand-700 border-brand-200";
  }
};

export const ScheduleRemindersPage: React.FC<ScheduleRemindersPageProps> = ({
  onSelectApplication,
  onNotificationsUpdated,
  refreshToken = 0,
}) => {
  const [activeTab, setActiveTab] = useState<ScheduleTab>("interviews");
  const [overview, setOverview] = useState<ScheduleOverview | null>(null);
  const [tzSetting, setTzSetting] = useState<TimezoneSetting | null>(null);
  const [interviews, setInterviews] = useState<InterviewItem[]>([]);
  const [assessments, setAssessments] = useState<AssessmentItem[]>([]);
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationFeed | null>(null);
  const [applications, setApplications] = useState<ApplicationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyMessage, setBusyMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Forms
  const [showInterviewForm, setShowInterviewForm] = useState(false);
  const [ivAppId, setIvAppId] = useState("");
  const [ivTitle, setIvTitle] = useState("Technical Interview Round");
  const [ivType, setIvType] = useState("technical");
  const [ivDateTime, setIvDateTime] = useState("");
  const [ivMeetingLink, setIvMeetingLink] = useState("");

  const [rescheduleTargetId, setRescheduleTargetId] = useState<string | null>(null);
  const [rescheduleNewDt, setRescheduleNewDt] = useState("");
  const [rescheduleReason, setRescheduleReason] = useState("");

  const [showAssessmentForm, setShowAssessmentForm] = useState(false);
  const [asAppId, setAsAppId] = useState("");
  const [asTitle, setAsTitle] = useState("Online Coding Assessment");
  const [asPlatform, setAsPlatform] = useState("HackerRank");
  const [asLink, setAsLink] = useState("");
  const [asDeadline, setAsDeadline] = useState("");

  const [showReminderForm, setShowReminderForm] = useState(false);
  const [remAppId, setRemAppId] = useState("");
  const [remTitle, setRemTitle] = useState("");
  const [remMessage, setRemMessage] = useState("");
  const [remTriggerAt, setRemTriggerAt] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, tz, ivs, assess, rems, notifs, apps] = await Promise.all([
        mailmindApi.getScheduleOverview(),
        mailmindApi.getTimezoneSetting(),
        mailmindApi.getInterviews(),
        mailmindApi.getAssessments(),
        mailmindApi.getReminders(),
        mailmindApi.getNotifications(false),
        mailmindApi.getApplications({ page: 1, page_size: 100 }),
      ]);
      setOverview(ov);
      setTzSetting(tz);
      setInterviews(ivs);
      setAssessments(assess);
      setReminders(rems);
      setNotifications(notifs);
      setApplications(apps.items);
      if (apps.items.length > 0) {
        setIvAppId((prev) => prev || apps.items[0].id);
        setAsAppId((prev) => prev || apps.items[0].id);
        setRemAppId((prev) => prev || apps.items[0].id);
      }
      onNotificationsUpdated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load schedule and reminders.");
    } finally {
      setLoading(false);
    }
  }, [onNotificationsUpdated]);

  useEffect(() => {
    void loadAll();
  }, [loadAll, refreshToken]);

  const handleTimezoneChange = async (newTz: string) => {
    setError(null);
    try {
      const updated = await mailmindApi.updateTimezoneSetting(newTz);
      setTzSetting(updated);
      setBusyMessage(`Timezone switched to ${updated.timezone}`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Timezone update failed.");
    }
  };

  const handleSyncFromEmails = async () => {
    setError(null);
    try {
      const res = await mailmindApi.syncScheduleFromEmails();
      setBusyMessage(
        `Scanned ${res.extractions_scanned} linked emails: +${res.interviews_created} interviews, +${res.assessments_created} assessments, +${res.reminders_created} reminders.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Schedule sync failed.");
    }
  };

  const handleDispatchReminders = async () => {
    setError(null);
    try {
      const res = await mailmindApi.dispatchReminders();
      setBusyMessage(
        `Sweep complete: ${res.reminders_dispatched} reminders sent, ${res.overdue_assessments_marked + res.overdue_interviews_marked} overdue marked, ${res.notifications_created} new alerts.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reminder sweep failed.");
    }
  };

  const handleCreateInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ivAppId || !ivTitle.trim()) return;
    setError(null);
    try {
      await mailmindApi.createInterview({
        application_id: ivAppId,
        title: ivTitle.trim(),
        interview_type: ivType,
        scheduled_at: ivDateTime ? new Date(ivDateTime).toISOString() : undefined,
        source_timezone: tzSetting?.timezone,
        meeting_link: ivMeetingLink.trim() || undefined,
      });
      setShowInterviewForm(false);
      setIvDateTime("");
      setIvMeetingLink("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create interview.");
    }
  };

  const handleRescheduleSubmit = async (interviewId: string) => {
    if (!rescheduleNewDt) return;
    setError(null);
    try {
      await mailmindApi.rescheduleInterview(interviewId, {
        new_scheduled_at: new Date(rescheduleNewDt).toISOString(),
        source_timezone: tzSetting?.timezone,
        reason: rescheduleReason.trim() || undefined,
      });
      setRescheduleTargetId(null);
      setRescheduleNewDt("");
      setRescheduleReason("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reschedule interview.");
    }
  };

  const handleCreateAssessment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!asAppId || !asTitle.trim()) return;
    setError(null);
    try {
      await mailmindApi.createAssessment({
        application_id: asAppId,
        title: asTitle.trim(),
        platform: asPlatform.trim() || undefined,
        assessment_link: asLink.trim() || undefined,
        deadline_at: asDeadline ? new Date(asDeadline).toISOString() : undefined,
        source_timezone: tzSetting?.timezone,
      });
      setShowAssessmentForm(false);
      setAsDeadline("");
      setAsLink("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create assessment.");
    }
  };

  const handleCreateReminder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!remTitle.trim() || !remTriggerAt) return;
    setError(null);
    try {
      await mailmindApi.createReminder({
        application_id: remAppId || undefined,
        title: remTitle.trim(),
        message: remMessage.trim(),
        trigger_at: new Date(remTriggerAt).toISOString(),
        source_timezone: tzSetting?.timezone,
      });
      setShowReminderForm(false);
      setRemTitle("");
      setRemMessage("");
      setRemTriggerAt("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create reminder.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Assessments, Interviews &amp; Reminders</h2>
          <p className="text-sm text-slate-500">
            Schedule tracking with timezone conversion, rescheduling history, overdue detection, and duplicate-safe reminders.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs">
            <Globe className="h-3.5 w-3.5 text-slate-500" />
            <select
              aria-label="User timezone"
              value={tzSetting?.timezone ?? "UTC"}
              onChange={(e) => void handleTimezoneChange(e.target.value)}
              className="bg-transparent font-medium text-slate-800 focus:outline-hidden"
            >
              {(tzSetting?.supported_timezones ?? ["UTC", "Asia/Kolkata", "America/New_York"]).map(
                (tz) => (
                  <option key={tz} value={tz}>
                    {tz}
                  </option>
                )
              )}
            </select>
          </div>

          <button
            type="button"
            onClick={() => void handleSyncFromEmails()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Sync from Emails
          </button>

          <button
            type="button"
            onClick={() => void handleDispatchReminders()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            <Bell className="h-3.5 w-3.5" />
            Check Due Reminders
          </button>
        </div>
      </div>

      {busyMessage && (
        <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <span>{busyMessage}</span>
          <button
            type="button"
            onClick={() => setBusyMessage(null)}
            className="text-emerald-700 underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Upcoming Interviews</span>
            <Video className="h-4 w-4 text-brand-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview?.upcoming_interviews.length ?? 0}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Active Assessments</span>
            <ClipboardCheck className="h-4 w-4 text-indigo-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview?.upcoming_assessments.length ?? 0}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Overdue Items</span>
            <AlertTriangle className="h-4 w-4 text-red-500" />
          </div>
          <p className="mt-2 text-2xl font-bold text-red-600">{overview?.overdue_count ?? 0}</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Pending Reminders / Unread</span>
            <Bell className="h-4 w-4 text-amber-500" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview?.pending_reminders_count ?? 0}{" "}
            <span className="text-sm font-medium text-slate-400">
              / {overview?.unread_notifications_count ?? 0} unread
            </span>
          </p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-2">
        {(
          [
            { id: "interviews", label: `Interviews (${interviews.length})` },
            { id: "assessments", label: `Assessments (${assessments.length})` },
            { id: "reminders", label: `Reminders (${reminders.length})` },
            {
              id: "notifications",
              label: `Notifications (${notifications?.unread_count ?? 0} unread)`,
            },
          ] as Array<{ id: ScheduleTab; label: string }>
        ).map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              activeTab === tab.id
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Loading schedule items...
        </div>
      ) : null}

      {/* Interviews Tab */}
      {!loading && activeTab === "interviews" && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button
              type="button"
              disabled={applications.length === 0}
              onClick={() => setShowInterviewForm((s) => !s)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
            >
              <Plus className="h-3.5 w-3.5" />
              Schedule Interview
            </button>
          </div>

          {showInterviewForm && (
            <form
              onSubmit={(e) => void handleCreateInterview(e)}
              className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4"
            >
              <select
                value={ivAppId}
                onChange={(e) => setIvAppId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              >
                {applications.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.company_name} — {a.role_title}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={ivTitle}
                onChange={(e) => setIvTitle(e.target.value)}
                placeholder="Interview title"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
                required
              />
              <select
                value={ivType}
                onChange={(e) => setIvType(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              >
                <option value="technical">Technical</option>
                <option value="hr">HR Screening</option>
                <option value="system_design">System Design</option>
                <option value="hiring_manager">Hiring Manager</option>
                <option value="panel">Panel</option>
              </select>
              <input
                type="datetime-local"
                value={ivDateTime}
                onChange={(e) => setIvDateTime(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              />
              <input
                type="url"
                value={ivMeetingLink}
                onChange={(e) => setIvMeetingLink(e.target.value)}
                placeholder="Meeting URL (optional)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs sm:col-span-2"
              />
              <div className="flex items-center gap-2 sm:col-span-2 justify-end">
                <button
                  type="button"
                  onClick={() => setShowInterviewForm(false)}
                  className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white"
                >
                  Save Interview
                </button>
              </div>
            </form>
          )}

          {interviews.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              No interviews scheduled yet. Link recruitment emails or schedule one manually.
            </div>
          ) : (
            <div className="space-y-3">
              {interviews.map((iv) => (
                <div
                  key={iv.id}
                  className="rounded-xl border border-slate-200 bg-white p-4 space-y-3"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                          Round {iv.round_number}
                        </span>
                        <h3 className="text-sm font-bold text-slate-900">{iv.title}</h3>
                        <span
                          className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize ${statusBadgeStyle(
                            iv.status
                          )}`}
                        >
                          {iv.status}
                        </span>
                        {iv.reschedule_count > 0 && (
                          <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-700">
                            Rescheduled {iv.reschedule_count}x
                          </span>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => onSelectApplication(iv.application_id)}
                        className="mt-1 text-xs font-medium text-brand-700 hover:underline"
                      >
                        {iv.company_name} — {iv.role_title}
                      </button>
                      <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-600">
                        <span className="inline-flex items-center gap-1">
                          <CalendarClock className="h-3.5 w-3.5 text-slate-400" />
                          {iv.scheduled_at_local
                            ? `${new Date(iv.scheduled_at_local).toLocaleString()} (${iv.user_timezone})`
                            : "Time TBD"}
                        </span>
                        {iv.meeting_link && (
                          <a
                            href={iv.meeting_link}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 font-medium text-brand-600 hover:underline"
                          >
                            <ExternalLink className="h-3.5 w-3.5" />
                            Join Meeting
                          </a>
                        )}
                      </div>
                    </div>

                    {["scheduled", "rescheduled", "overdue"].includes(iv.status) && (
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() => setRescheduleTargetId(iv.id)}
                          className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          Reschedule
                        </button>
                        <button
                          type="button"
                          onClick={() => void mailmindApi.completeInterview(iv.id).then(loadAll)}
                          className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Complete
                        </button>
                        <button
                          type="button"
                          onClick={() => void mailmindApi.cancelInterview(iv.id).then(loadAll)}
                          className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs font-medium text-red-700 hover:bg-red-100"
                        >
                          <XCircle className="h-3.5 w-3.5" />
                          Cancel
                        </button>
                      </div>
                    )}
                  </div>

                  {rescheduleTargetId === iv.id && (
                    <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                      <input
                        type="datetime-local"
                        value={rescheduleNewDt}
                        onChange={(e) => setRescheduleNewDt(e.target.value)}
                        className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="text"
                        value={rescheduleReason}
                        onChange={(e) => setRescheduleReason(e.target.value)}
                        placeholder="Reason (optional)"
                        className="flex-1 min-w-[160px] rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => void handleRescheduleSubmit(iv.id)}
                        className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        Confirm Reschedule
                      </button>
                      <button
                        type="button"
                        onClick={() => setRescheduleTargetId(null)}
                        className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs text-slate-600"
                      >
                        Close
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Assessments Tab */}
      {!loading && activeTab === "assessments" && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button
              type="button"
              disabled={applications.length === 0}
              onClick={() => setShowAssessmentForm((s) => !s)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Assessment
            </button>
          </div>

          {showAssessmentForm && (
            <form
              onSubmit={(e) => void handleCreateAssessment(e)}
              className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4"
            >
              <select
                value={asAppId}
                onChange={(e) => setAsAppId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              >
                {applications.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.company_name} — {a.role_title}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={asTitle}
                onChange={(e) => setAsTitle(e.target.value)}
                placeholder="Assessment title"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
                required
              />
              <input
                type="text"
                value={asPlatform}
                onChange={(e) => setAsPlatform(e.target.value)}
                placeholder="Platform (e.g. HackerRank)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              />
              <input
                type="datetime-local"
                value={asDeadline}
                onChange={(e) => setAsDeadline(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              />
              <input
                type="url"
                value={asLink}
                onChange={(e) => setAsLink(e.target.value)}
                placeholder="Assessment link (optional)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs sm:col-span-2"
              />
              <div className="flex items-center gap-2 sm:col-span-2 justify-end">
                <button
                  type="button"
                  onClick={() => setShowAssessmentForm(false)}
                  className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white"
                >
                  Save Assessment
                </button>
              </div>
            </form>
          )}

          {assessments.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              No assessments tracked yet. Sync linked assessment emails or add one manually.
            </div>
          ) : (
            <div className="space-y-3">
              {assessments.map((a) => (
                <div
                  key={a.id}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-bold text-slate-900">{a.title}</h3>
                      {a.platform && (
                        <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700">
                          {a.platform}
                        </span>
                      )}
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize ${statusBadgeStyle(
                          a.status
                        )}`}
                      >
                        {a.status}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => onSelectApplication(a.application_id)}
                      className="mt-1 text-xs font-medium text-brand-700 hover:underline"
                    >
                      {a.company_name} — {a.role_title}
                    </button>
                    <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-600">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5 text-slate-400" />
                        Deadline:{" "}
                        {a.deadline_at_local
                          ? `${new Date(a.deadline_at_local).toLocaleString()} (${a.user_timezone})`
                          : "No deadline parsed"}
                      </span>
                      {a.assessment_link && (
                        <a
                          href={a.assessment_link}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 font-medium text-brand-600 hover:underline"
                        >
                          <ExternalLink className="h-3.5 w-3.5" />
                          Open Test Link
                        </a>
                      )}
                    </div>
                  </div>

                  {["scheduled", "overdue"].includes(a.status) && (
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => void mailmindApi.completeAssessment(a.id).then(loadAll)}
                        className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-medium text-emerald-700"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Mark Completed
                      </button>
                      <button
                        type="button"
                        onClick={() => void mailmindApi.cancelAssessment(a.id).then(loadAll)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600"
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Reminders Tab */}
      {!loading && activeTab === "reminders" && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => setShowReminderForm((s) => !s)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <Plus className="h-3.5 w-3.5" />
              New Custom Reminder
            </button>
          </div>

          {showReminderForm && (
            <form
              onSubmit={(e) => void handleCreateReminder(e)}
              className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4"
            >
              <select
                value={remAppId}
                onChange={(e) => setRemAppId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              >
                <option value="">General Reminder (No application)</option>
                {applications.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.company_name} — {a.role_title}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={remTitle}
                onChange={(e) => setRemTitle(e.target.value)}
                placeholder="Reminder title"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
                required
              />
              <input
                type="datetime-local"
                value={remTriggerAt}
                onChange={(e) => setRemTriggerAt(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
                required
              />
              <input
                type="text"
                value={remMessage}
                onChange={(e) => setRemMessage(e.target.value)}
                placeholder="Notes / message"
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs"
              />
              <div className="sm:col-span-2 lg:col-span-4 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowReminderForm(false)}
                  className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Create Reminder
                </button>
              </div>
            </form>
          )}

          {reminders.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              No reminders scheduled yet.
            </div>
          ) : (
            <div className="space-y-2.5">
              {reminders.map((r) => (
                <div
                  key={r.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-slate-900">{r.title}</span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold capitalize ${statusBadgeStyle(
                          r.status
                        )}`}
                      >
                        {r.status}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{r.message}</p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Trigger: {new Date(r.trigger_at_local).toLocaleString()} ({r.user_timezone})
                    </p>
                  </div>
                  {r.status === "pending" && (
                    <button
                      type="button"
                      onClick={() => void mailmindApi.dismissReminder(r.id).then(loadAll)}
                      className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                    >
                      Dismiss
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Notifications Tab */}
      {!loading && activeTab === "notifications" && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => void mailmindApi.markAllNotificationsRead().then(loadAll)}
              className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Mark All Read
            </button>
          </div>
          {!notifications || notifications.items.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              No notifications yet.
            </div>
          ) : (
            <div className="space-y-2.5">
              {notifications.items.map((n) => (
                <div
                  key={n.id}
                  className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 ${
                    n.is_read
                      ? "border-slate-200 bg-white"
                      : "border-brand-200 bg-brand-50/40"
                  }`}
                >
                  <div>
                    <div className="flex items-center gap-2">
                      {!n.is_read && <span className="h-2 w-2 rounded-full bg-brand-600" />}
                      <span className="text-sm font-bold text-slate-900">{n.title}</span>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600">
                        {n.severity}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-700">{n.message}</p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {new Date(n.created_at_local).toLocaleString()}
                    </p>
                  </div>
                  {!n.is_read && (
                    <button
                      type="button"
                      onClick={() => void mailmindApi.markNotificationRead(n.id).then(loadAll)}
                      className="rounded-lg border border-brand-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-brand-700 hover:bg-brand-50"
                    >
                      Mark Read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

