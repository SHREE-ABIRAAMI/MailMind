import React from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Inbox,
  Mail,
  Star,
} from "lucide-react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CategoryBadge } from "../components/CategoryBadge";
import type { DashboardOverview } from "../types/email";

interface OverviewPageProps {
  overview: DashboardOverview | null;
  loading: boolean;
  error: string | null;
  onSelectEmail: (emailId: string) => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  overview,
  loading,
  error,
  onSelectEmail,
}) => {
  if (loading && !overview) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-28 animate-pulse rounded-xl bg-white border border-slate-200" />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Failed to load dashboard overview: {error}
      </div>
    );
  }

  if (!overview) return null;

  const stats = [
    {
      label: "Synchronized Emails",
      value: overview.total_emails,
      icon: Inbox,
      tone: "text-brand-600 bg-brand-50",
    },
    {
      label: "Unread Emails",
      value: overview.unread_emails,
      icon: Mail,
      tone: "text-sky-600 bg-sky-50",
    },
    {
      label: "Important Emails",
      value: overview.important_emails,
      icon: Star,
      tone: "text-amber-600 bg-amber-50",
    },
    {
      label: "Needs Review (Low Conf.)",
      value: overview.uncertain_emails,
      icon: AlertTriangle,
      tone: "text-rose-600 bg-rose-50",
    },
  ];

  const chartData = overview.category_distribution.filter((d) => d.count > 0);

  return (
    <div className="space-y-6">
      {!overview.connected_account.connected && (
        <div className="flex flex-col justify-between gap-4 rounded-xl border border-indigo-200 bg-indigo-50 p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-base font-semibold text-indigo-950">
              Connect your Gmail account to start synchronizing real emails
            </h2>
            <p className="mt-1 text-sm text-indigo-800">
              MailMind uses official read-only Google OAuth 2.0 to fetch and classify your inbox
              across 12 categories.
            </p>
          </div>
          <Link
            to="/settings"
            className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
          >
            <span>Configure Gmail</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  {card.label}
                </span>
                <span className={`rounded-lg p-2 ${card.tone}`}>
                  <Icon className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">{card.value}</p>
            </div>
          );
        })}
      </div>

      {/* Chart + Recent Emails */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Category Distribution</h2>
              <p className="text-xs text-slate-500">
                User corrections applied: {overview.corrected_emails}
              </p>
            </div>
            <Link to="/categories" className="text-xs font-medium text-brand-600 hover:underline">
              All 12 categories
            </Link>
          </div>

          {chartData.length === 0 ? (
            <div className="flex h-64 flex-col items-center justify-center text-center text-sm text-slate-500">
              <p>No synchronized emails yet.</p>
              <p className="mt-1 text-xs text-slate-400">
                Category metrics will appear automatically after your first Gmail sync.
              </p>
            </div>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 16 }}>
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={96}
                    tick={{ fontSize: 11, fill: "#334155" }}
                  />
                  <Tooltip />
                  <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                    {chartData.map((entry) => (
                      <Cell key={entry.slug} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-3">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Recent Emails</h2>
            <Link to="/inbox" className="text-xs font-medium text-brand-600 hover:underline">
              Open full inbox
            </Link>
          </div>

          {overview.recent_emails.length === 0 ? (
            <div className="flex h-64 flex-col items-center justify-center text-center text-sm text-slate-500">
              <p>Your synchronized inbox is currently empty.</p>
              <p className="mt-1 text-xs text-slate-400">
                Connect Gmail in Settings and click Sync Gmail to fetch messages.
              </p>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {overview.recent_emails.map((email) => (
                <li key={email.id}>
                  <button
                    type="button"
                    onClick={() => onSelectEmail(email.id)}
                    className="flex w-full items-start justify-between gap-3 py-3 text-left hover:bg-slate-50 rounded-lg px-2 transition"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        {!email.is_read && (
                          <span className="h-2 w-2 rounded-full bg-brand-600 shrink-0" />
                        )}
                        <span className="truncate text-sm font-semibold text-slate-900">
                          {email.subject}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate text-xs text-slate-500">
                        {email.sender} — {email.snippet}
                      </p>
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <CategoryBadge
                        name={email.effective_category.name}
                        color={email.effective_category.color}
                      />
                      <span className="text-[11px] text-slate-400">
                        {new Date(email.received_at).toLocaleDateString()}
                      </span>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {overview.latest_sync && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3 text-xs text-slate-600">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>
              Latest sync ({overview.latest_sync.sync_type}):{" "}
              <strong className="uppercase">{overview.latest_sync.status}</strong> —{" "}
              {overview.latest_sync.messages_fetched} fetched, {overview.latest_sync.messages_new}{" "}
              new, {overview.latest_sync.messages_classified} classified
            </span>
          </div>
          <span>{new Date(overview.latest_sync.started_at).toLocaleString()}</span>
        </div>
      )}
    </div>
  );
};

