import React, { useEffect, useState } from "react";
import {
  Calendar,
  ExternalLink,
  Mail,
  Plus,
  Save,
  X,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import {
  APPLICATION_STATUSES,
  type ApplicationDetail,
  type ApplicationStatus,
} from "../types/applications";

interface ApplicationDetailDrawerProps {
  applicationId: string | null;
  onClose: () => void;
  onUpdated: () => void;
  onSelectEmail: (emailId: string) => void;
}

export const ApplicationDetailDrawer: React.FC<ApplicationDetailDrawerProps> = ({
  applicationId,
  onClose,
  onUpdated,
  onSelectEmail,
}) => {
  const [detail, setDetail] = useState<ApplicationDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [status, setStatus] = useState<ApplicationStatus>("Saved");
  const [notes, setNotes] = useState("");
  const [jobRef, setJobRef] = useState("");
  const [saving, setSaving] = useState(false);

  const [evTitle, setEvTitle] = useState("");
  const [evType, setEvType] = useState("interview_completed");
  const [evRound, setEvRound] = useState("");
  const [evNewStatus, setEvNewStatus] = useState<string>("");
  const [evNotes, setEvNotes] = useState("");
  const [addingEvent, setAddingEvent] = useState(false);

  const loadDetail = async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await mailmindApi.getApplicationDetail(id);
      setDetail(res);
      setStatus(res.status);
      setNotes(res.notes);
      setJobRef(res.external_job_ref ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load application.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!applicationId) {
      setDetail(null);
      return;
    }
    void loadDetail(applicationId);
  }, [applicationId]);

  if (!applicationId) return null;

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await mailmindApi.updateApplication(detail.id, {
        status,
        notes,
        external_job_ref: jobRef,
      });
      setDetail(updated);
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed.");
    } finally {
      setSaving(false);
    }
  };

  const handleAddEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail || !evTitle.trim()) return;
    setAddingEvent(true);
    setError(null);
    try {
      const updated = await mailmindApi.addApplicationEvent(detail.id, {
        event_type: evType,
        title: evTitle.trim(),
        round_number: evRound ? Number(evRound) : undefined,
        new_status: evNewStatus ? (evNewStatus as ApplicationStatus) : undefined,
        notes: evNotes.trim() || undefined,
      });
      setDetail(updated);
      setStatus(updated.status);
      setEvTitle("");
      setEvRound("");
      setEvNewStatus("");
      setEvNotes("");
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add event.");
    } finally {
      setAddingEvent(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
    >
      <div className="relative flex h-full w-full max-w-3xl flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="min-w-0 pr-4">
            <h2 className="truncate text-lg font-semibold text-slate-900">
              {detail ? `${detail.role_title} — ${detail.company_name}` : "Loading..."}
            </h2>
            {detail && (
              <p className="mt-0.5 text-xs text-slate-500">
                Status: <strong>{detail.status}</strong> • Round: {detail.current_round} • Source:{" "}
                {detail.source_type}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
            aria-label="Close application drawer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading && <p className="text-sm text-slate-500">Loading application details...</p>}
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {detail && (
            <>
              {/* Status & Details Update */}
              <form
                onSubmit={handleUpdate}
                className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Application Status &amp; Details
                  </h3>
                  {detail.job_url && (
                    <a
                      href={detail.job_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline"
                    >
                      <span>Original Job Posting</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">Status</label>
                    <select
                      value={status}
                      onChange={(e) => setStatus(e.target.value as ApplicationStatus)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                    >
                      {APPLICATION_STATUSES.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1">
                      Job ID / External Ref
                    </label>
                    <input
                      type="text"
                      value={jobRef}
                      onChange={(e) => setJobRef(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="text-xs">
                  <label className="block font-semibold text-slate-700 mb-1">Notes</label>
                  <textarea
                    rows={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>

                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={saving}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
                  >
                    <Save className="h-3.5 w-3.5" />
                    <span>{saving ? "Saving..." : "Update Application"}</span>
                  </button>
                </div>
              </form>

              {/* Chronological Recruitment Timeline */}
              <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-3">
                <h3 className="text-sm font-semibold text-slate-900">
                  Chronological Recruitment Timeline ({detail.events.length})
                </h3>
                <ol className="relative border-l border-slate-200 ml-2.5 space-y-4 pl-5">
                  {detail.events.map((ev) => (
                    <li key={ev.id} className="relative">
                      <span className="absolute -left-[25px] top-1 h-2.5 w-2.5 rounded-full bg-brand-600 ring-4 ring-white" />
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <span className="font-semibold text-slate-900">
                          {ev.title}
                          {ev.round_number ? ` (Round ${ev.round_number})` : ""}
                        </span>
                        <span className="inline-flex items-center gap-1 text-slate-400">
                          <Calendar className="h-3 w-3" />
                          {new Date(ev.event_at).toLocaleString()}
                        </span>
                      </div>
                      {ev.notes && <p className="mt-1 text-xs text-slate-600">{ev.notes}</p>}
                      {ev.source_email_id && (
                        <button
                          type="button"
                          onClick={() => onSelectEmail(ev.source_email_id!)}
                          className="mt-1 inline-flex items-center gap-1 text-[11px] font-medium text-brand-600 hover:underline"
                        >
                          <Mail className="h-3 w-3" />
                          <span>View Source Email</span>
                        </button>
                      )}
                    </li>
                  ))}
                </ol>
              </div>

              {/* Add Manual Event (Round / Assessment / Follow-up) */}
              <form
                onSubmit={handleAddEvent}
                className="rounded-xl border border-slate-200 bg-white p-4 space-y-3"
              >
                <h3 className="text-sm font-semibold text-slate-900">Add Recruitment Event</h3>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
                  <input
                    type="text"
                    required
                    value={evTitle}
                    onChange={(e) => setEvTitle(e.target.value)}
                    placeholder="Event title (e.g. Completed Round 2 System Design)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <select
                    value={evType}
                    onChange={(e) => setEvType(e.target.value)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="interview_completed">Interview Completed</option>
                    <option value="interview_scheduled">Interview Scheduled</option>
                    <option value="assessment_completed">Assessment Completed</option>
                    <option value="follow_up">Follow-up Sent</option>
                    <option value="manual_note">Manual Note</option>
                  </select>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={evRound}
                    onChange={(e) => setEvRound(e.target.value)}
                    placeholder="Round # (optional)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <select
                    value={evNewStatus}
                    onChange={(e) => setEvNewStatus(e.target.value)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">Keep current status</option>
                    {APPLICATION_STATUSES.map((st) => (
                      <option key={st} value={st}>
                        Move to: {st}
                      </option>
                    ))}
                  </select>
                </div>
                <input
                  type="text"
                  value={evNotes}
                  onChange={(e) => setEvNotes(e.target.value)}
                  placeholder="Optional notes..."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={addingEvent}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    <span>{addingEvent ? "Adding..." : "Add Event"}</span>
                  </button>
                </div>
              </form>

              {/* Linked Emails */}
              <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-2">
                <h3 className="text-sm font-semibold text-slate-900">
                  Associated Recruitment Emails ({detail.linked_emails.length})
                </h3>
                {detail.linked_emails.length === 0 ? (
                  <p className="text-xs text-slate-500">No linked recruitment emails yet.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 text-xs">
                    {detail.linked_emails.map((le) => (
                      <li key={le.association_id} className="py-2 flex items-center justify-between gap-2">
                        <div className="min-w-0">
                          <p className="font-medium text-slate-900 truncate">{le.subject}</p>
                          <p className="text-slate-500">
                            {le.sender} • Confidence {Math.round(le.confidence_score * 100)}% (
                            {le.confirmation_status})
                          </p>
                        </div>
                        <button
                          type="button"
                          onClick={() => onSelectEmail(le.email_id)}
                          className="shrink-0 text-brand-600 font-medium hover:underline"
                        >
                          Open
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

