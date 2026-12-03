import React, { useCallback, useEffect, useState } from "react";
import {
  Calendar,
  CheckCircle2,
  ExternalLink,
  FileSearch,
  Mail,
  MessageSquareText,
  RefreshCw,
  Save,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type { ExtractionRecord, PaginatedExtractions } from "../types/recruitment";

interface RecruitmentIntelPageProps {
  onSelectEmail: (emailId: string) => void;
}

const INTENT_OPTIONS = [
  "job_opportunity_alert",
  "recruiter_outreach",
  "application_acknowledgement",
  "shortlisting_update",
  "assessment_invitation",
  "technical_interview_invitation",
  "hr_interview_invitation",
  "next_round_notification",
  "interview_rescheduling",
  "interview_cancellation",
  "rejection_email",
  "offer_letter",
  "document_verification",
  "onboarding_instructions",
];

export const RecruitmentIntelPage: React.FC<RecruitmentIntelPageProps> = ({
  onSelectEmail,
}) => {
  const [search, setSearch] = useState("");
  const [intentFilter, setIntentFilter] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedExtractions | null>(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [scanMsg, setScanMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [editing, setEditing] = useState<ExtractionRecord | null>(null);
  const [editCompany, setEditCompany] = useState("");
  const [editRole, setEditRole] = useState("");
  const [editJobId, setEditJobId] = useState("");
  const [editStage, setEditStage] = useState("");
  const [editDate, setEditDate] = useState("");
  const [editTime, setEditTime] = useState("");
  const [editTz, setEditTz] = useState("");
  const [editNextAction, setEditNextAction] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const loadExtractions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await mailmindApi.getExtractions({
        page,
        page_size: 15,
        intent: intentFilter || undefined,
        search: search.trim() || undefined,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load recruitment extractions.");
    } finally {
      setLoading(false);
    }
  }, [page, intentFilter, search]);

  useEffect(() => {
    void loadExtractions();
  }, [loadExtractions]);

  const handleScanAll = async () => {
    setScanning(true);
    setScanMsg(null);
    setError(null);
    try {
      const res = await mailmindApi.extractAllRecruitment();
      setScanMsg(
        `Processed ${res.processed} email(s): extracted ${res.extracted} recruitment communications.`
      );
      await loadExtractions();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Extraction scan failed.");
    } finally {
      setScanning(false);
    }
  };

  const startEditing = (rec: ExtractionRecord) => {
    const f = rec.effective_fields;
    setEditing(rec);
    setEditCompany(String(f.company_name ?? ""));
    setEditRole(String(f.job_role ?? ""));
    setEditJobId(String(f.job_id ?? ""));
    setEditStage(rec.recruitment_stage);
    setEditDate(String(f.interview_date ?? ""));
    setEditTime(String(f.interview_time ?? ""));
    setEditTz(String(f.timezone ?? ""));
    setEditNextAction(String(f.required_next_action ?? ""));
    setEditNotes(rec.correction_notes ?? "");
  };

  const handleSaveCorrection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    setSaving(true);
    setError(null);
    try {
      await mailmindApi.correctExtraction(editing.id, {
        corrected_fields: {
          company_name: editCompany.trim() || null,
          job_role: editRole.trim() || null,
          job_id: editJobId.trim() || null,
          interview_date: editDate.trim() || null,
          interview_time: editTime.trim() || null,
          timezone: editTz.trim() || null,
          required_next_action: editNextAction.trim() || null,
        },
        recruitment_stage: editStage.trim() || undefined,
        correction_notes: editNotes.trim() || undefined,
      });
      setEditing(null);
      await loadExtractions();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save correction.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Recruitment Email Understanding &amp; Extraction
          </h2>
          <p className="text-xs text-slate-500">
            14-intent hierarchical classification and traceable entity/date extraction from
            recruitment emails.
          </p>
        </div>

        <button
          type="button"
          onClick={handleScanAll}
          disabled={scanning}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${scanning ? "animate-spin" : ""}`} />
          <span>{scanning ? "Extracting..." : "Scan Recruitment Emails"}</span>
        </button>
      </div>

      {scanMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
          {scanMsg}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2">
        <input
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          placeholder="Search subject, sender, or email text..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={intentFilter}
          onChange={(e) => {
            setIntentFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All 14 Recruitment Intents</option>
          {INTENT_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>
              {opt.replace(/_/g, " ")}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Loading recruitment extractions...
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500 space-y-2">
          <FileSearch className="mx-auto h-8 w-8 text-slate-300" />
          <p className="font-medium text-slate-700">No recruitment extractions recorded yet.</p>
          <p className="text-xs text-slate-400">
            Synchronize Gmail emails classified as Recruitment or click{" "}
            <strong>Scan Recruitment Emails</strong>.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {data.items.map((rec) => {
            const f = rec.effective_fields;
            const meetLink = f.meeting_link ? String(f.meeting_link) : null;
            const assessLink = f.assessment_link ? String(f.assessment_link) : null;

            return (
              <div
                key={rec.id}
                className="rounded-xl border border-slate-200 bg-white p-5 space-y-3 shadow-2xs"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1 min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
                        {rec.recruitment_stage}
                      </span>
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] text-slate-700 capitalize">
                        {rec.recruitment_intent.replace(/_/g, " ")} (
                        {Math.round(rec.intent_confidence * 100)}%)
                      </span>
                      {rec.thread_context_used && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-sky-50 border border-sky-200 px-2 py-0.5 text-[11px] font-medium text-sky-700">
                          <MessageSquareText className="h-3 w-3" />
                          Thread Context
                        </span>
                      )}
                      {rec.user_verified && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                          <CheckCircle2 className="h-3 w-3" />
                          Verified
                        </span>
                      )}
                    </div>
                    <h3 className="text-sm font-semibold text-slate-900 truncate">
                      {rec.source_email_subject}
                    </h3>
                    <p className="text-xs text-slate-500">
                      From: {rec.source_email_sender} •{" "}
                      {new Date(rec.source_email_received_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onSelectEmail(rec.email_id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      <Mail className="h-3.5 w-3.5" />
                      <span>Source Email</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => startEditing(rec)}
                      className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
                    >
                      Review / Correct
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-4">
                  <div>
                    <span className="text-slate-500 block">Company</span>
                    <strong className="text-slate-900">
                      {String(f.company_name || "Unknown")}
                    </strong>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Job Role</span>
                    <strong className="text-slate-900">{String(f.job_role || "Unknown")}</strong>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Job / Ref ID</span>
                    <strong className="text-slate-900">
                      {String(f.job_id || f.application_reference || "Unknown")}
                    </strong>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Schedule / Deadline</span>
                    <strong className="inline-flex items-center gap-1 text-slate-900">
                      <Calendar className="h-3 w-3 text-slate-400" />
                      {f.interview_date
                        ? `${f.interview_date}${f.interview_time ? ` ${f.interview_time}` : ""}${
                            f.timezone ? ` ${f.timezone}` : ""
                          }`
                        : f.assessment_deadline
                        ? String(f.assessment_deadline).slice(0, 16)
                        : "Unknown"}
                    </strong>
                  </div>
                </div>

                {Boolean(f.required_next_action) && (
                  <p className="text-xs text-slate-700">
                    <span className="font-semibold">Next Action:</span>{" "}
                    {String(f.required_next_action)}
                  </p>
                )}

                <div className="flex flex-wrap items-center gap-3 text-xs">
                  {meetLink && (
                    <a
                      href={meetLink}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-medium text-brand-600 hover:underline"
                    >
                      <span>Meeting Link</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                  {assessLink && (
                    <a
                      href={assessLink}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-medium text-brand-600 hover:underline"
                    >
                      <span>Assessment Link</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                  {Object.keys(rec.evidence_spans).length > 0 && (
                    <span className="text-slate-500">
                      Evidence traced for:{" "}
                      {Object.keys(rec.evidence_spans)
                        .map((k) => `${k} (${rec.evidence_spans[k].source})`)
                        .join(", ")}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Correction Modal */}
      {editing && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
          role="dialog"
          aria-modal="true"
        >
          <form
            onSubmit={handleSaveCorrection}
            className="w-full max-w-xl rounded-xl bg-white p-6 shadow-2xl space-y-4"
          >
            <h3 className="text-base font-semibold text-slate-900">
              Verify &amp; Correct Extracted Fields
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Company Name</label>
                <input
                  type="text"
                  value={editCompany}
                  onChange={(e) => setEditCompany(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Job Role</label>
                <input
                  type="text"
                  value={editRole}
                  onChange={(e) => setEditRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Job ID</label>
                <input
                  type="text"
                  value={editJobId}
                  onChange={(e) => setEditJobId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Recruitment Stage
                </label>
                <input
                  type="text"
                  value={editStage}
                  onChange={(e) => setEditStage(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Interview Date (YYYY-MM-DD)
                </label>
                <input
                  type="text"
                  value={editDate}
                  onChange={(e) => setEditDate(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Time (HH:MM)</label>
                  <input
                    type="text"
                    value={editTime}
                    onChange={(e) => setEditTime(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Timezone</label>
                  <input
                    type="text"
                    value={editTz}
                    onChange={(e) => setEditTz(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
            </div>
            <div className="text-xs">
              <label className="block font-semibold text-slate-700 mb-1">Required Next Action</label>
              <input
                type="text"
                value={editNextAction}
                onChange={(e) => setEditNextAction(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="text-xs">
              <label className="block font-semibold text-slate-700 mb-1">Notes</label>
              <input
                type="text"
                value={editNotes}
                onChange={(e) => setEditNotes(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditing(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
              >
                <Save className="h-3.5 w-3.5" />
                <span>{saving ? "Saving..." : "Save Verification"}</span>
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};

