import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  Link2,
  RefreshCw,
  ShieldCheck,
  Unlink,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type { GmailAccountStatus, SyncLog } from "../types/email";

interface SettingsPageProps {
  gmailStatus: GmailAccountStatus | null;
  syncing: boolean;
  onTriggerSync: (fullSync?: boolean) => void;
  onRefreshStatus: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  gmailStatus,
  syncing,
  onTriggerSync,
  onRefreshStatus,
}) => {
  const [searchParams] = useSearchParams();
  const [syncLogs, setSyncLogs] = useState<SyncLog[]>([]);
  const [actionError, setActionError] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);

  const oauthCallbackState = searchParams.get("gmail");
  const oauthCallbackReason = searchParams.get("reason");

  const loadLogs = () => {
    mailmindApi
      .getSyncLogs(15)
      .then(setSyncLogs)
      .catch(() => {
        // handled silently if empty
      });
  };

  useEffect(() => {
    loadLogs();
  }, [gmailStatus, syncing]);

  const handleConnectGmail = async () => {
    setConnecting(true);
    setActionError(null);
    try {
      const { auth_url } = await mailmindApi.getGmailConnectUrl();
      window.location.href = auth_url;
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Unable to start Gmail OAuth flow.");
      setConnecting(false);
    }
  };

  const handleDisconnect = async () => {
    if (!window.confirm("Disconnect your Gmail account? Stored OAuth tokens will be cleared.")) {
      return;
    }
    setActionError(null);
    try {
      await mailmindApi.disconnectGmail();
      onRefreshStatus();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to disconnect Gmail.");
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {oauthCallbackState === "connected" && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
          <CheckCircle2 className="h-5 w-5 shrink-0" />
          <span>
            Gmail connected successfully! Initial email synchronization has been queued.
          </span>
        </div>
      )}
      {oauthCallbackState === "error" && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <span>Gmail OAuth failed: {oauthCallbackReason || "Unknown authorization error"}</span>
        </div>
      )}
      {actionError && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {actionError}
        </div>
      )}

      {/* Gmail Connection Card */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Gmail OAuth 2.0 Integration</h2>
            <p className="mt-1 text-sm text-slate-500">
              Connect a real Gmail account using read-only scope (
              <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">gmail.readonly</code>).
              MailMind never modifies, sends, or deletes your emails.
            </p>
          </div>

          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
              gmailStatus?.status === "connected"
                ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                : gmailStatus?.status === "reauth_required"
                ? "bg-amber-50 text-amber-800 border border-amber-200"
                : "bg-slate-100 text-slate-700 border border-slate-200"
            }`}
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            {gmailStatus?.status ?? "disconnected"}
          </span>
        </div>

        {!gmailStatus?.oauth_configured && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 space-y-1.5">
            <p className="font-semibold">Google Cloud OAuth Credentials Not Configured</p>
            <p>
              Set <code className="font-mono">GOOGLE_CLIENT_ID</code> and{" "}
              <code className="font-mono">GOOGLE_CLIENT_SECRET</code> in your root{" "}
              <code className="font-mono">.env</code> file (see{" "}
              <code className="font-mono">docs/OAUTH_SETUP.md</code>), then restart the backend.
            </p>
          </div>
        )}

        {gmailStatus?.connected ? (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
              <div>
                <p className="font-semibold text-slate-900">{gmailStatus.email_address}</p>
                <p className="text-xs text-slate-500">
                  Synced emails in DB: {gmailStatus.total_emails} • Last sync:{" "}
                  {gmailStatus.last_synced_at
                    ? new Date(gmailStatus.last_synced_at).toLocaleString()
                    : "Never"}
                </p>
                {gmailStatus.last_error && (
                  <p className="mt-1 text-xs text-rose-700">Last notice: {gmailStatus.last_error}</p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => onTriggerSync(false)}
                  disabled={syncing}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
                  <span>Incremental Sync</span>
                </button>
                <button
                  type="button"
                  onClick={() => onTriggerSync(true)}
                  disabled={syncing}
                  className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                >
                  Full Re-Sync
                </button>
                <button
                  type="button"
                  onClick={handleDisconnect}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3.5 py-2 text-xs font-semibold text-red-700 hover:bg-red-50"
                >
                  <Unlink className="h-3.5 w-3.5" />
                  <span>Disconnect</span>
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div>
            <button
              type="button"
              onClick={handleConnectGmail}
              disabled={connecting || !gmailStatus?.oauth_configured}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Link2 className="h-4 w-4" />
              <span>{connecting ? "Redirecting to Google..." : "Connect Gmail Account"}</span>
            </button>
          </div>
        )}
      </div>

      {/* Sync Logs */}
      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h3 className="mb-3 text-base font-semibold text-slate-900">Synchronization History</h3>
        {syncLogs.length === 0 ? (
          <p className="text-sm text-slate-500">No synchronization runs recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left text-slate-600">
                <tr>
                  <th className="px-3 py-2 font-semibold">Started</th>
                  <th className="px-3 py-2 font-semibold">Type</th>
                  <th className="px-3 py-2 font-semibold">Status</th>
                  <th className="px-3 py-2 font-semibold">Fetched</th>
                  <th className="px-3 py-2 font-semibold">New</th>
                  <th className="px-3 py-2 font-semibold">Classified</th>
                  <th className="px-3 py-2 font-semibold">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {syncLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="px-3 py-2 whitespace-nowrap">
                      {new Date(log.started_at).toLocaleString()}
                    </td>
                    <td className="px-3 py-2 capitalize">{log.sync_type}</td>
                    <td className="px-3 py-2">
                      <span
                        className={`rounded-full px-2 py-0.5 font-medium ${
                          log.status === "completed"
                            ? "bg-emerald-50 text-emerald-700"
                            : log.status === "failed"
                            ? "bg-red-50 text-red-700"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {log.status}
                      </span>
                    </td>
                    <td className="px-3 py-2">{log.messages_fetched}</td>
                    <td className="px-3 py-2">{log.messages_new}</td>
                    <td className="px-3 py-2">{log.messages_classified}</td>
                    <td className="px-3 py-2 text-slate-500">{log.error_summary || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

