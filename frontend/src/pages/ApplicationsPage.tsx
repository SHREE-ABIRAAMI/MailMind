import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Link2,
  Plus,
  RefreshCw,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import {
  APPLICATION_STATUSES,
  type ApplicationStatus,
  type PaginatedApplications,
  type PendingAssociation,
} from "../types/applications";

interface ApplicationsPageProps {
  onSelectApplication: (applicationId: string) => void;
  onSelectEmail: (emailId: string) => void;
  refreshToken: number;
}

export const ApplicationsPage: React.FC<ApplicationsPageProps> = ({
  onSelectApplication,
  onSelectEmail,
  refreshToken,
}) => {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedApplications | null>(null);
  const [pending, setPending] = useState<PendingAssociation[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncingLinks, setSyncingLinks] = useState(false);
  const [syncNotice, setSyncNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newCompany, setNewCompany] = useState("");
  const [newRole, setNewRole] = useState("");
  const [newJobRef, setNewJobRef] = useState("");
  const [newLocation, setNewLocation] = useState("");
  const [newUrl, setNewUrl] = useState("");
  const [newStatus, setNewStatus] = useState<ApplicationStatus>("Applied");
  const [newNotes, setNewNotes] = useState("");
  const [creating, setCreating] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [appsRes, pendRes] = await Promise.all([
        mailmindApi.getApplications({
          page,
          page_size: 20,
          status: statusFilter || undefined,
          search: search.trim() || undefined,
        }),
        mailmindApi.getPendingAssociations(),
      ]);
      setData(appsRes);
      setPending(pendRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load applications.");
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter, search, refreshToken]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleSyncLinks = async () => {
    setSyncingLinks(true);
    setSyncNotice(null);
    setError(null);
    try {
      const res = await mailmindApi.syncAssociations();
      setSyncNotice(
        `Evaluated ${res.evaluated} recruitment email(s): ${res.auto_linked} auto-linked, ${res.needs_confirmation} need confirmation, ${res.unlinked} unlinked.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Association sync failed.");
    } finally {
      setSyncingLinks(false);
    }
  };

  const handleCreateManual = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      await mailmindApi.createApplication({
        company_name: newCompany.trim(),
        role_title: newRole.trim(),
        external_job_ref: newJobRef.trim() || undefined,
        location: newLocation.trim() || undefined,
        job_url: newUrl.trim() || undefined,
        status: newStatus,
        notes: newNotes.trim(),
      });
      setShowCreateModal(false);
      setNewCompany("");
      setNewRole("");
      setNewJobRef("");
      setNewLocation("");
      setNewUrl("");
      setNewNotes("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create application.");
    } finally {
      setCreating(false);
    }
  };

  const handleResolvePending = async (
    assocId: string,
    payload: {
      action: "link_existing" | "create_application" | "reject";
      application_id?: string;
      company_name?: string;
      role_title?: string;
      initial_status?: ApplicationStatus;
    }
  ) => {
    setError(null);
    try {
      await mailmindApi.resolveAssociation(assocId, payload);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resolve association.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Job Application Lifecycle Tracker
          </h2>
          <p className="text-xs text-slate-500">
            Track user-confirmed applications across 12 stages with confidence-scored recruitment
            email linking.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleSyncLinks}
            disabled={syncingLinks}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${syncingLinks ? "animate-spin" : ""}`} />
            <span>{syncingLinks ? "Linking Emails..." : "Sync Email Links"}</span>
          </button>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            <span>Add Application</span>
          </button>
        </div>
      </div>

      {syncNotice && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-3 text-xs text-indigo-900">
          {syncNotice}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Pending Disambiguation / Unlinked Recruitment Emails */}
      {pending.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-900">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            <span>
              Pending Recruitment Email Confirmations ({pending.length})
            </span>
          </div>
          <div className="space-y-2.5">
            {pending.map((p) => (
              <div
                key={p.association_id}
                className="rounded-lg border border-amber-200 bg-white p-3.5 text-xs space-y-2"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="font-semibold text-slate-900">{p.email_subject}</p>
                    <p className="text-slate-500">
                      {p.email_sender} • Extracted: {p.extracted_company || "Unknown company"} /{" "}
                      {p.extracted_role || "Unknown role"}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => onSelectEmail(p.email_id)}
                    className="text-brand-600 font-medium hover:underline"
                  >
                    Inspect Email
                  </button>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {p.candidates.map((cand) => (
                    <button
                      key={cand.application_id}
                      type="button"
                      onClick={() =>
                        handleResolvePending(p.association_id, {
                          action: "link_existing",
                          application_id: cand.application_id,
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-md border border-indigo-200 bg-indigo-50 px-2.5 py-1 font-medium text-indigo-800 hover:bg-indigo-100"
                    >
                      <Link2 className="h-3 w-3" />
                      <span>
                        Link to {cand.company_name} — {cand.role_title} (
                        {Math.round(cand.score * 100)}%)
                      </span>
                    </button>
                  ))}

                  {p.extracted_company && p.extracted_role && (
                    <button
                      type="button"
                      onClick={() =>
                        handleResolvePending(p.association_id, {
                          action: "create_application",
                          company_name: p.extracted_company || undefined,
                          role_title: p.extracted_role || undefined,
                          initial_status: "Application Acknowledged",
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-1 font-medium text-emerald-800 hover:bg-emerald-100"
                    >
                      <CheckCircle2 className="h-3 w-3" />
                      <span>Create &amp; Link Application</span>
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() =>
                      handleResolvePending(p.association_id, { action: "reject" })
                    }
                    className="rounded-md border border-slate-200 px-2.5 py-1 text-slate-600 hover:bg-slate-100"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            ))}
          </div>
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
          placeholder="Search company, role, or Job ID..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All 12 Statuses</option>
          {APPLICATION_STATUSES.map((st) => (
            <option key={st} value={st}>
              {st}
            </option>
          ))}
        </select>
      </div>

      {/* Applications List */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading applications...</div>
        ) : !data || data.items.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500 space-y-2">
            <Building2 className="mx-auto h-8 w-8 text-slate-300" />
            <p className="font-medium text-slate-700">No applications tracked yet.</p>
            <p className="text-xs text-slate-400">
              Save or confirm applications from Job Discovery / Recommended Jobs, add manually, or
              sync recruitment emails.
            </p>
          </div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {data.items.map((app) => (
              <li key={app.id}>
                <button
                  type="button"
                  onClick={() => onSelectApplication(app.id)}
                  className="flex w-full flex-col gap-2 px-5 py-4 text-left hover:bg-slate-50 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-base font-semibold text-slate-900">
                        {app.role_title}
                      </span>
                      <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
                        {app.status}
                      </span>
                      {app.current_round > 0 && (
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                          Round {app.current_round}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-600">
                      <strong>{app.company_name}</strong>
                      {app.location ? ` • ${app.location}` : ""}
                      {app.external_job_ref ? ` • Ref: ${app.external_job_ref}` : ""}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-3 text-xs text-slate-500">
                    <span>{app.event_count} events</span>
                    <span>{app.linked_email_count} emails</span>
                    <span>{new Date(app.updated_at).toLocaleDateString()}</span>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Create Modal */}
      {showCreateModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
          role="dialog"
          aria-modal="true"
        >
          <form
            onSubmit={handleCreateManual}
            className="w-full max-w-lg rounded-xl bg-white p-6 shadow-2xl space-y-4"
          >
            <h3 className="text-base font-semibold text-slate-900">
              Add Job Application (User-Confirmed)
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Company *</label>
                <input
                  type="text"
                  required
                  value={newCompany}
                  onChange={(e) => setNewCompany(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Job Role *</label>
                <input
                  type="text"
                  required
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Job ID</label>
                <input
                  type="text"
                  value={newJobRef}
                  onChange={(e) => setNewJobRef(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Location</label>
                <input
                  type="text"
                  value={newLocation}
                  onChange={(e) => setNewLocation(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Initial Status</label>
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value as ApplicationStatus)}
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
                <label className="block font-semibold text-slate-700 mb-1">Listing URL</label>
                <input
                  type="url"
                  value={newUrl}
                  onChange={(e) => setNewUrl(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div className="text-xs">
              <label className="block font-semibold text-slate-700 mb-1">Notes</label>
              <textarea
                rows={2}
                value={newNotes}
                onChange={(e) => setNewNotes(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={creating}
                className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
              >
                {creating ? "Creating..." : "Create Application"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};

